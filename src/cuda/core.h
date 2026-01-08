#pragma once
#include <cstddef>
#include <cuda_runtime_api.h>

struct InitInfo {
    cudaIpcMemHandle_t ipc_mem_handle;
    size_t size;
    size_t offset;
};

InitInfo get_init_info(int rank, int world_size);
