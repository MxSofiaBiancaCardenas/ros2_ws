#!/usr/bin/env python3
import random
import math
import rclpy
from rclpy.node import Node
from turtlesim.srv import Spawn, Kill
from functools import partial
from robot_interfaces.msg import Turtle, TurtleArray
from robot_interfaces.srv import CatchTurtle

class TurtleSpawnerNode(Node):
    def __init__(self):
        super().__init__("turtle_spawner")

        # Parameters
        self.declare_parameter("turtle_name_prefix", "turtle")
        self.declare_parameter("spawn_frequency", 0.8)
        self.name_prefix_ = self.get_parameter("turtle_name_prefix").value
        self.spawn_freq_ = self.get_parameter("spawn_frequency").value

        self.turtle_counter_ = 1
        self.alive_turtles_ = []

        # Publishers
        self.alive_turtles_pub_ = self.create_publisher(
            TurtleArray, "alive_turtles", 10)
        
        # Service Clients
        self.spawn_client_ = self.create_client(Spawn, "/spawn") # spawn client
        self.kill_client_ = self.create_client(Kill, "/kill") # kill client
        
        # Services
        self.catch_turtle_service = self.create_service(
            CatchTurtle, "catch_turtle", self.callback_catch_turtle)
        
        # Timers
        self.spawn_timer_ = self.create_timer(
            1.0/self.spawn_freq_ , self.spawn_turtle)

    def callback_catch_turtle(self, request: CatchTurtle.Request, response: CatchTurtle.Response):
        self.call_kill_service(request.name)
        response.success = True
        return response

    def publish_alive_turtle(self):
        msg = TurtleArray()
        msg.turtle_count = self.alive_turtles_
        self.alive_turtles_pub_.publish(msg)
        
    def spawn_turtle(self):
        self.turtle_counter_ += 1
        name = self.name_prefix_ + str(self.turtle_counter_)
        x = random.uniform(0.0, 11.0)
        y = random.uniform(0.0, 11.0)
        theta = random.uniform(0.0, 2*math.pi)
        self.call_spawn_service(name, x, y, theta)
        
    def call_spawn_service(self, turtle_name, x, y, theta): # for service
        while not self.spawn_client_.wait_for_service(1.0):
            self.get_logger().warn("Waiting for Turtle Spawner Service")
            
        request = Spawn.Request()
        request.x = x
        request.y = y
        request.theta = theta
        request.name = turtle_name
        
        future = self.spawn_client_.call_async(request)
        future.add_done_callback(
            partial(self.callback_spawn_service, request=request))
            
    def callback_spawn_service(self, future, request: Spawn.Request):
        response : Spawn.Response = future.result()
        if response != "":
            self.get_logger().info("New turtle: " + response.name)
            new_turtle = Turtle()
            new_turtle.name = response.name
            new_turtle.x = request.x
            new_turtle.y = request.y
            new_turtle.theta = request.theta
            self.alive_turtles_.append(new_turtle)
            self.publish_alive_turtle()
            
    def call_kill_service(self, turtle_name):
        while not self.kill_client_.wait_for_service(1.0):
            self.get_logger().warn("Waiting for Turtle Killer Service")

        request = Kill.Request()
        request.name = turtle_name

        future = self.kill_client_.call_async(request)
        future.add_done_callback(partial(self.callback_kill_service, turtle_name=turtle_name))

    def callback_kill_service(self, future, turtle_name):
        for (i, turtle) in enumerate(self.alive_turtles_):
            if turtle.name == turtle_name:
                del self.alive_turtles_[i]
                self.publish_alive_turtle()
                break
        

def main(args=None):
    rclpy.init(args=args)
    node = TurtleSpawnerNode()
    # node.call_spawn_service("turtle2", 4.0, 3.0, 2.0)
    # node.call_spawn_service("turtle3", 1.0, 7.0, 8.0)
    rclpy.spin(node)
    rclpy.shutdown()

if __name__ == "__main__":
    main()