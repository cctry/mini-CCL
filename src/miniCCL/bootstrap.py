import asyncio
import logging
from miniCCL import __impl_mini_ccl as _impl

logger = logging.getLogger(__name__)

BOOTSTRAP_SUCCESS_CODE = b"\x01"
BOOTSTRAP_FAILURE_CODE = b"\x00"


class BootstrapServer:
    TIMEOUT = 30  # 30 seconds timeout

    def __init__(self, world_size: int, port: int) -> None:
        self.world_size = world_size
        self.port = port
        self.init_info_map: dict[int, bytes] = {}

        self.all_arrived = asyncio.Condition()
        self.is_success = True

    def listen(self) -> None:
        try:
            asyncio.run(self.listen_coro())
        except asyncio.TimeoutError:
            raise TimeoutError(f"Bootstrap failed to finish in {self.TIMEOUT} seconds")
        except Exception as e:
            raise ConnectionError(f"Failed to listen on port {self.port}: {e}")

    async def listen_coro(self) -> None:
        server = await asyncio.start_server(self.handle_join, "0.0.0.0", self.port)
        async with asyncio.timeout(self.TIMEOUT):
            async with server:
                await server.serve_forever()

    async def handle_join(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ):
        rank = int.from_bytes(await reader.readexactly(4), "big")
        world_size = int.from_bytes(await reader.readexactly(4), "big")
        init_info = await reader.read(-1)
        if rank >= self.world_size:
            self.is_success = False
            raise ValueError(f"Received {rank=}, expected rank < {self.world_size}")
        if world_size != self.world_size:
            raise ValueError(
                f"Received {world_size=} from {rank=}, expected {self.world_size}"
            )
        if rank in self.init_info_map:
            self.is_success = False
            raise ValueError(f"Received {rank=}, expected unique rank")
        self.init_info_map[rank] = init_info
        async with self.all_arrived:
            if not self.is_success:
                writer.write(BOOTSTRAP_FAILURE_CODE)
                await writer.drain()
                return  # someone else failed, we can't proceed
            if len(self.init_info_map) == self.world_size:
                self.all_arrived.notify_all()
            else:
                await self.all_arrived.wait()

        if not self.is_success:
            writer.write(BOOTSTRAP_FAILURE_CODE)
            await writer.drain()
            return  # someone else failed, we can't proceed

        assert len(self.init_info_map) == self.world_size
        writer.write(BOOTSTRAP_SUCCESS_CODE)
        for _, init_info in self.init_info_map.items():
            writer.write(init_info)
        await writer.drain()


class BootstrapClient:
    TIMEOUT = 10

    def __init__(self, rank: int, world_size: int, port: int) -> None:
        self.rank = rank
        self.world_size = world_size
        self.port = port

    async def _connect_coro(self):
        async with asyncio.timeout(self.TIMEOUT):  # 10 seconds timeout
            reader, writer = await asyncio.open_connection("localhost", self.port)
            init_info = _impl.get_init_info(self.rank, self.world_size)
            writer.write(self.rank.to_bytes(4, "big"))
            writer.write(self.world_size.to_bytes(4, "big"))
            writer.write(init_info)
            await writer.drain()
            status = await reader.readexactly(1)
            if status != BOOTSTRAP_SUCCESS_CODE:
                raise ConnectionError("Bootstrap failed")
            all_init_info = [
                await reader.readexactly(len(init_info)) for _ in range(self.world_size)
            ]
            _impl.finalize_bootstrap(all_init_info)  # TODO: Implement this

    def connect(self):
        try:
            asyncio.run(self._connect_coro())
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Failed to connect to bootstrap server in {self.TIMEOUT} seconds"
            )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to bootstrap server: {e}")
