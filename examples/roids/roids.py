"""Start Roids with board buttons on import. Call roids.main() to replay."""

from roids_core import main


# Let the first import finish when the player exits with Ctrl-C.
try:
    main()
except KeyboardInterrupt:
    pass
