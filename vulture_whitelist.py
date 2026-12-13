# Whitelist for vulture.
#
# Vulture analyses only the `src/` directory. Names listed here are referenced
# below so that vulture treats them as "used". They are the public API of the
# library: they are consumed by the test suite (tests/) and by external users,
# which vulture cannot see.

from ru.hse.client.Client import Client

# `Client` is the top-level entry point of the client library. It is not
# imported by any other module inside `src/`, so vulture reports it as unused;
# in reality it is instantiated by the tests and by end users.
Client
