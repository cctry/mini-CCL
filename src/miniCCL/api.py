# def initialize(world_size: int, rank: int, bootstrap_port: int = 17899):
#     if rank == 0:
#         server = BootstrapServer(world_size, bootstrap_port)
#         server.listen()

#     client = BootstrapClient(rank, world_size, bootstrap_port)
#     client.connect()

#     del server  # close the server
