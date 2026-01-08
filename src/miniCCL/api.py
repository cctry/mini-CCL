from typing import TypeAlias
from miniCCL import __impl_mini_ccl as _impl
from miniCCL.bootstrap import BootstrapServer, BootstrapClient

InitInfo: TypeAlias = _impl.InitInfo


def initialize(world_size: int, rank: int, bootstrap_port: int = 17899):
    if rank == 0:
        server = BootstrapServer(world_size, bootstrap_port)
        server.listen()

    client = BootstrapClient(rank, world_size, bootstrap_port)
    client.connect()

    del server  # close the server
