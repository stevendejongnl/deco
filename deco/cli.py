import argparse
import json

from deco.service import default_service


def build_parser():
    parser = argparse.ArgumentParser(prog="deco")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("nodes")
    commands.add_parser("clients")
    commands.add_parser("unlock")
    commands.add_parser("client").add_argument("mac")
    pin = commands.add_parser("pin")
    pin.add_argument("mac")
    pin.add_argument("node")
    rename = commands.add_parser("rename")
    rename.add_argument("mac")
    rename.add_argument("name")
    commands.add_parser("rename-file").add_argument("path")
    commands.add_parser("remove").add_argument("macs", nargs="+")
    commands.add_parser("unpin").add_argument("mac")
    return parser


def execute(service, arguments):
    if arguments.command == "unlock":
        return service.guard.unlock()
    if arguments.command in ("nodes", "clients"):
        return getattr(service, arguments.command)()
    if arguments.command == "client":
        return service.client(arguments.mac)
    if arguments.command == "rename":
        return service.rename({arguments.mac: arguments.name})
    if arguments.command == "rename-file":
        with open(arguments.path) as handle:
            return service.rename(json.load(handle))
    if arguments.command == "remove":
        return service.remove(arguments.macs)
    return service.prefer(arguments.mac, getattr(arguments, "node", None))


def main():
    arguments = build_parser().parse_args()
    print(json.dumps(execute(default_service(), arguments), indent=2))


if __name__ == "__main__":
    main()
