cmake_minimum_required(VERSION 3.16)
project(factory_balancing_calculator_cpp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# 第一阶段：无第三方依赖的核心规划内核（C++11/14 也可编译）。
# 后续 Qt 6 界面作为独立 target 加入，不把 GUI 依赖带进核心。
add_executable(fbc_core_tests tests/test_core.cpp)
target_include_directories(fbc_core_tests PRIVATE src)
if(MSVC)
  target_compile_options(fbc_core_tests PRIVATE /W4)
else()
  target_compile_options(fbc_core_tests PRIVATE -Wall -Wextra)
endif()
enable_testing()
add_test(NAME fbc_core_tests COMMAND fbc_core_tests)
