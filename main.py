from typing import Literal

import click

from logger_conf import setup_logging
from socket_server import (
    MainSocketServer,
    SecondarySocketServer,
    SocketServer,
)

SocketServerType = Literal["main", "secondary"]

setup_logging()


@click.command()
@click.option("--host", "host", default="localhost")
@click.option("--port", "port", default=5000)
@click.option(
    "--type", "type", default="secondary", type=click.Choice(["main", "secondary"])
)
@click.option(
    "--main-host",
    "main_host",
    default="localhost",
    help="Main server host (for secondary servers)",
)
@click.option(
    "--main-port",
    "main_port",
    default=5000,
    help="Main server port (for secondary servers)",
)
def main(host: str, port: int, type: SocketServerType, main_host: str, main_port: int):
    socket_server: SocketServer

    if type == "main":
        socket_server = MainSocketServer(host=host, port=port)
    else:
        socket_server = SecondarySocketServer(
            host=host, port=port, main_host=main_host, main_port=main_port
        )

    socket_server.start_server()


if __name__ == "__main__":
    main()
