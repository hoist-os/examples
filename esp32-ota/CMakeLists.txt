cmake_minimum_required(VERSION 3.22)
set(PROJECT_VER "0.1.0")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# Builds only what main/CMakeLists.txt names, which takes a minute and not ten.
idf_build_set_property(MINIMAL_BUILD ON)
project(blink)
