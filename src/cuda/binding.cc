#include <nanobind/nanobind.h>
#include "core.h"

namespace nb = nanobind;

NB_MODULE(_core, m) {
    m.doc() = "mini-CCL core module";

    m.def("get_init_info", [](int rank, int world_size) -> nb::bytes {
        auto info = get_init_info(rank, world_size);
        const char *data = reinterpret_cast<const char *>(&info);
        return nb::bytes(data, sizeof(info));
    });

    m.def("get_init_info_size", []() -> size_t { return sizeof(InitInfo); });

    m.def("finalize_bootstrap", [](const nb::bytes &init_info) {
        auto info = reinterpret_cast<const InitInfo *>(init_info.data());
        // TODO: Implement this
    });
}