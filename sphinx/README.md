# Build the guides and API reference

From the repository root, use Python 3.11 or newer to create a local
environment and build the Read the Docs HTML pages.

```sh
python3 -m venv NOTES/sphinx-env
. NOTES/sphinx-env/bin/activate
python -m pip install -r sphinx/requirements.txt
make -C sphinx html
```

Open the generated `doc/index.html` in a browser. Run
`make -C sphinx html` again after editing the README, the driver comments or
the files in this directory.

`generate.py` splits the root README into guides. The Driver API page combines
the README examples with signatures and expandable parameter notes from
the `///` comments in `src/s3lcd.c`. The alphabetical index links directly
to the corresponding classes, methods and functions on that page.
The bus signatures come from the README. No connected display or ESP-IDF
installation is needed. The site includes the firmware, Python files and
screenshots linked from the guides. Other repository links open GitHub.

Add a `### program_name` entry to `sphinx/examples.md` for each new installer
program. The build uses the `PROGRAMS` and `XBOX_PROGRAMS` mappings in
`utils/examples.py` to generate download links and launch commands.
Place native-resolution screenshots in `docs/examples/` and link each from
its entry with `![Description](../docs/examples/program_name.png)`.

Sphinx checks references and treats warnings as errors. Generated sources
and cached doctrees stay in `NOTES/sphinx-src/` and `NOTES/sphinx-doctrees/`.

## Publish to the local web server

After installing the dependencies above, run this from the repository root.

```sh
./sphinx/publish.sh
```

The script uses `NOTES/sphinx-env/bin/python` when available. Set `PYTHON`
to select another interpreter. It builds a fresh HTML site under `NOTES/`
and uses `rsync` to copy it to `/var/www/html/s3lcd` only after the build
succeeds. Run the script as your normal user. It invokes `sudo` for the
copy if needed. Files absent from the build remain on the server.

To test with a different destination, pass an absolute local directory
you can write to. For example, run `./sphinx/publish.sh "$PWD/NOTES/site"`.
