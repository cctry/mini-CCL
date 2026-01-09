#pragma once
#include <cstdlib>
#include <cuda_runtime_api.h>
#include <spdlog/spdlog.h>

#define CHECK_CUDA(call)                                                                           \
    do {                                                                                           \
        cudaError_t err = (call);                                                                  \
        if (err != cudaSuccess) {                                                                  \
            spdlog::error("CUDA error: {}", cudaGetErrorString(err));                              \
            std::exit(1);                                                                          \
        }                                                                                          \
    } while (0)
