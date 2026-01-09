import pytest
import multiprocessing as mp
import time
from miniCCL.bootstrap import BootstrapServer, BootstrapClient


def run_server(world_size, port, result_queue):
    server = BootstrapServer(world_size, port)
    try:
        server.listen()
        result_queue.put(("success", server.init_info_map))
    except Exception as e:
        result_queue.put(("error", str(e)))


def run_client(rank, world_size, port):
    client = BootstrapClient(rank, world_size, port)
    try:
        client.connect()
        return "success"
    except Exception as e:
        return f"error: {str(e)}"


def test_bootstrap_success(port=1789):
    world_size = 2

    result_queue = mp.Queue()
    server_process = mp.Process(
        target=run_server, args=(world_size, port, result_queue)
    )
    server_process.start()

    client_processes = []
    client_results = mp.Queue()
    for rank in range(world_size):
        p = mp.Process(
            target=lambda r: client_results.put(run_client(r, world_size, port)),
            args=(rank,),
        )
        p.start()
        client_processes.append(p)

    for p in client_processes:
        p.join()

    server_process.join(timeout=10)
    if server_process.is_alive():
        server_process.terminate()
        pytest.fail("Server timed out")

    server_result = result_queue.get()
    assert server_result[0] == "success"
    assert len(server_result[1]) == world_size  # init_info_map 完整

    for _ in range(world_size):
        client_result = client_results.get()
        assert client_result == "success"


def test_bootstrap_failure_duplicate_rank(port=1789):
    world_size = 2

    result_queue = mp.Queue()
    server_process = mp.Process(
        target=run_server, args=(world_size, port, result_queue)
    )
    server_process.start()

    client_processes = []
    client_results = mp.Queue()
    for _ in range(2):
        p = mp.Process(
            target=lambda: client_results.put(run_client(0, world_size, port))
        )
        p.start()
        client_processes.append(p)
        time.sleep(0.5)

    for p in client_processes:
        p.join()
    server_process.join(timeout=10)
    if server_process.is_alive():
        server_process.terminate()

    server_result = result_queue.get()
    assert server_result[0] == "error"
    assert "Rank failed to join" in server_result[1]

    errors = 0
    for _ in range(2):
        client_result = client_results.get()
        if "error" in client_result:
            errors += 1
    assert errors > 0
