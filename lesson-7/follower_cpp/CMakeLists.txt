cmake_minimum_required(VERSION 3.8)
project(follower_cpp)

# WHY default to Release: colcon builds with NO optimisation unless told, and an unoptimised C++
# build can be slower than you expect (the benchmark would be unfair to C++)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

set(CMAKE_CXX_STANDARD 17)
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(nav_msgs REQUIRED)

# The node (needs ROS)
add_executable(follow_waypoints src/follow_waypoints.cpp)
target_include_directories(follow_waypoints PRIVATE include)
ament_target_dependencies(follow_waypoints rclcpp geometry_msgs nav_msgs)

# The benchmark (plain C++, no ROS)
add_executable(follower_bench src/bench.cpp)
target_include_directories(follower_bench PRIVATE include)

install(TARGETS follow_waypoints follower_bench DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch config DESTINATION share/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  ament_add_gtest(test_controller test/test_controller.cpp)
  target_include_directories(test_controller PRIVATE include)
endif()

ament_package()
