PYTHON ?= python3
HTMLDIR ?= ../doc
SOURCES = ../NOTES/sphinx-src
export PYTHONDONTWRITEBYTECODE = 1
export TMPDIR = $(abspath ../NOTES)

.PHONY: html publish
html:
	mkdir -p "$(SOURCES)"
	$(PYTHON) generate.py "$(SOURCES)"
	$(PYTHON) -m sphinx -b html -W -n -c . -d ../NOTES/sphinx-doctrees "$(SOURCES)" "$(HTMLDIR)"

publish:
	./publish.sh "$(abspath ../docs)"
