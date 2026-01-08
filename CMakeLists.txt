cmake_minimum_required(VERSION 3.20)
project(mini_CCL VERSION 0.1.0 LANGUAGES CUDA CXX)

set(CMAKE_CUDA_ARCHITECTURES 90 90a 100 100a 103 103a)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CUDA_STANDARD 20)

include(FetchContent)

find_package(Threads REQUIRED)
find_package(CUDAToolkit REQUIRED)

# Spdlog
include(FetchContent)
FetchContent_Declare(
    spdlog
    GIT_REPOSITORY https://github.com/gabime/spdlog.git
    GIT_TAG        v1.14.1   # Use the latest stable tag (check releases for newer)
)

FetchContent_MakeAvailable(spdlog)

# Python 

find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)
execute_process(
    COMMAND "${Python_EXECUTABLE}" -c "import nanobind; print(nanobind.cmake_dir())"
    OUTPUT_VARIABLE nanobind_CMAKE_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
    RESULT_VARIABLE _nanobind_result
)

if(NOT _nanobind_result EQUAL 0)
    message(FATAL_ERROR "Failed to query nanobind.cmake_dir()")
endif()

include("${nanobind_CMAKE_DIR}/nanobind-config.cmake")


file(GLOB_RECURSE CUDA_SOURCES CONFIGURE_DEPENDS "src/*.cu")
file(GLOB_RECURSE CXX_SOURCES CONFIGURE_DEPENDS "src/*.cc")

nanobind_add_module(__impl_mini_ccl ${CUDA_SOURCES} ${CXX_SOURCES})
target_link_libraries(__impl_mini_ccl PRIVATE spdlog::spdlog Threads::Threads CUDA::cudart)

install(TARGETS __impl_mini_ccl LIBRARY DESTINATION miniCCL)
