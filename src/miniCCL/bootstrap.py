import asyncio
import logging
from . import _core as _impl

logger = logging.getLogger(__name__)

BOOTSTRAP_SUCCESS_CODE = b"\x01"
BOOTSTRAP_FAILURE_CODE = b"\x00"

INIT_INFO_SIZE = _impl.get_init_info_size()


class BootstrapServer:
    TIMEOUT = 30  # 30 seconds timeout

    def __init__(self, world_size: int, port: int) -> None:
        self.world_size = world_size
        self.port = port
        self.init_info_map: dict[int, bytes] = {}

        self.arrived = asyncio.Condition()
        self.all_arrived = asyncio.Event()
        self.is_success = True

    def listen(self) -> None:
        try:
            asyncio.run(self.listen_coro())
        except asyncio.TimeoutError:
            raise TimeoutError(f"Bootstrap failed to finish in {self.TIMEOUT} seconds")
        except Exception as e:
            raise RuntimeError(f"Bootstrap failed: {e}")

    async def listen_coro(self) -> None:
        server = await asyncio.start_server(self.handle_join, "0.0.0.0", self.port)
        try:
            fut = asyncio.wait_for(self.all_arrived.wait(), timeout=self.TIMEOUT)
            await fut
            if not self.is_success:
                raise RuntimeError("Rank failed to join")
        finally:
            server.close()
            await server.wait_closed()

    async def handle_join(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ):
        failed_reason: None | str = None
        rank = int.from_bytes(await reader.readexactly(4), "big")
        world_size = int.from_bytes(await reader.readexactly(4), "big")
        init_info = await reader.readexactly(INIT_INFO_SIZE)
        if rank >= self.world_size:
            self.is_success = False
            failed_reason = f"Received {rank=}, expected rank < {self.world_size}"
        if world_size != self.world_size:
            self.is_success = False
            failed_reason = (
                f"Received {world_size=} from {rank=}, expected {self.world_size}"
            )
        if rank in self.init_info_map:
            self.is_success = False
            failed_reason = f"Received {rank=}, expected unique rank"
        self.init_info_map[rank] = init_info

        async with self.arrived:
            self.arrived.notify_all()
            while len(self.init_info_map) < self.world_size:
                if not self.is_success:
                    break
                await self.arrived.wait()
        self.all_arrived.set()

        writer.write(
            BOOTSTRAP_SUCCESS_CODE if self.is_success else BOOTSTRAP_FAILURE_CODE
        )
        if self.is_success:
            assert len(self.init_info_map) == self.world_size
            for _, init_info in self.init_info_map.items():
                writer.write(init_info)
        await writer.drain()
        if not self.is_success:
            raise ValueError(failed_reason)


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
            all_init_info = await reader.readexactly(INIT_INFO_SIZE * self.world_size)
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
