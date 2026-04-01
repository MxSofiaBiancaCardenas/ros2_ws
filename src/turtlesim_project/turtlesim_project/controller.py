#!/usr/bin/env python3
import math
import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from functools import partial
from robot_interfaces.msg import Turtle, TurtleArray
from robot_interfaces.srv import CatchTurtle

class TurtleControllerNode(Node):
	def __init__(self):
		super().__init__("turtle_controller")
		# self.target_x = 2.0
		# self.target_y = 1.0

		# Parameters
		self.declare_parameter("catch_closer_turtle", True)
		self.catch_closer_turtle_ = self.get_parameter("catch_closer_turtle").value

		self.pose_: Pose = None
		self.alive_turtles_ : Turtle = None

		# Publishers
		self.velocity_pub_ = self.create_publisher(
			Twist, "/turtle1/cmd_vel", 10)
		
		# Subscribers
		self.pose_sub_ = self.create_subscription(
			Pose, "/turtle1/pose", self.callback_turtle_pose, 10)
		self.alive_turtles_sub_ = self.create_subscription(
			TurtleArray, "alive_turtles", self.callback_alive_turtles, 10)
		
		# Service Clients
		self.catch_turtle_client_ = self.create_client(CatchTurtle, "catch_turtle")

		# Timers
		self.control_loop_timer_ = self.create_timer(
			0.01, self.control_loop)
		 
	def callback_turtle_pose(self, msg: Pose):
		self.pose_ = msg

	def callback_alive_turtles(self, msg: TurtleArray):
		if len(msg.turtle_count) > 0:
			if self.catch_closer_turtle_:
				closest_turtle = None
				closest_turtle_distance = None

				for turtle in msg.turtle_count:
					dist_x = turtle.x - self.pose_.x
					dist_y = turtle.y - self.pose_.y
					distance_hyp = math.hypot(dist_x, dist_y)
					if closest_turtle == None or distance_hyp < closest_turtle_distance:
						closest_turtle = turtle
						closest_turtle_distance = distance_hyp
				self.alive_turtles_ = closest_turtle
			else:
				self.alive_turtles_ = msg.turtle_count[0]
		
	def control_loop(self):
		if self.pose_ == None or self.alive_turtles_ == None:
			return
		
		dist_x = self.alive_turtles_.x - self.pose_.x
		dist_y = self.alive_turtles_.y - self.pose_.y
		distance_hyp = math.hypot(dist_x, dist_y)
		# distance_hyp = math.sqrt(dist_x * dist_x + dist_y * dist_y)
		
		command = Twist()
		
		if distance_hyp > 0.5:
			# position
			command.linear.x = 2*distance_hyp # 1*distance_hyp
			
            # orientation
			target_theta = math.atan2(dist_y, dist_x)
			theta_diff = target_theta - self.pose_.theta
			if theta_diff > math.pi:
				theta_diff -= 2*math.pi
			elif theta_diff < -math.pi:
				theta_diff += 2*math.pi
				
			command.angular.z = 6*theta_diff # 3*distance_hyp
		else:
			# target reach
			command.linear.x = 0.0
			command.angular.z = 0.0
			self.call_catch_turtle_service(self.alive_turtles_.name)
			self.alive_turtles_ = None
			
		self.velocity_pub_.publish(command)

	def call_catch_turtle_service(self, turtle_name):
		while not self.catch_turtle_client_.wait_for_service(1.0):
			self.get_logger().warn("Waiting for Turtle Catcher Service")
		
		request = CatchTurtle.Request()
		request.name = turtle_name
		
		future = self.catch_turtle_client_.call_async(request)
		future.add_done_callback(
			partial(self.callback_catch_turtle_service, turtle_name=turtle_name))

	def callback_catch_turtle_service(self, future, turtle_name):
		response: CatchTurtle.Response = future.result()
		if not response.success:
			self.get_logger().error("Turtle " + turtle_name + " could not be removed")

def main(args=None):
	rclpy.init(args=args)
	node = TurtleControllerNode()
	rclpy.spin(node)
	rclpy.shutdown()

if __name__ == "__main__":
	main()