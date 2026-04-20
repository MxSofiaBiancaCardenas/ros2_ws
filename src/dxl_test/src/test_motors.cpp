#include "rclcpp/rclcpp.hpp"
#include "dxl_test/xl330_driver.hpp"
#include <thread>

using namespace std::chrono_literals;

int main()
{
    int dxl_id_1 = 10;
    int dxl_id_2 = 20;

    auto driver = XL330Driver("dev/ttyACM0");
    driver.init();
    std::this_thread::sleep_for(std::chrono::seconds(1));

    // TEST Velocity control
    driver.activateWithVelocityMode(dxl_id_1);
    driver.activateWithVelocityMode(dxl_id_2);
    driver.setTargetVelocityRadianPerSec(dxl_id_1, 3.14159);

    return 0;
}