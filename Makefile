.PHONY: help test validate steps notebook banner build dev clean

# Delete a target whose recipe failed, so a half-written file is rebuilt.
.DELETE_ON_ERROR:

# Python commands run through uv, using the versions pinned in uv.lock.

ROOT  := $(CURDIR)
BUILD := $(ROOT)/build

CHAPTER   ?= array_sorting
PORT      ?= 2720
BOOK_PORT ?= 8000
# Path the site is served under, e.g. /algorithms-visualized. Set by CI.
BASE_URL  ?=
# Public address written into sitemap.xml and robots.txt. Set by CI.
SITE_URL  ?= http://localhost:$(BOOK_PORT)$(BASE_URL)

CHAPTERS   := $(filter-out __init__,$(notdir $(basename $(wildcard algoviz/chapters/*.py))))
PSEUDOCODE := $(wildcard pseudocode/*.py pseudocode/*/*.py)
ALGOVIZ    := $(wildcard algoviz/*.py algoviz/chapters/*.py)

help:
	@echo "make test                       run the test suite"
	@echo "make validate [CHAPTER=...]     say what is wrong with a chapter (default: all of them)"
	@echo "make steps [CHAPTER=...]        put a chapter's steps in one picture per algorithm"
	@echo "make notebook [CHAPTER=...]     edit a chapter's notebook (default array_sorting)"
	@echo "make banner                     redraw the banner and link preview images"
	@echo "make build                      build the site into book/_build/  (npx)"
	@echo "make dev                        build the site and serve it on :$(BOOK_PORT)"
	@echo "make clean                      delete everything generated"

# ---------------------------------------------------------------------------
# Python
# ---------------------------------------------------------------------------
test:
	uv run pytest -q

# CHAPTER has a default for `make notebook`; only one that was given counts here.
validate:
	uv run python utils/validate.py $(if $(filter command line environment,$(origin CHAPTER)),$(CHAPTER))

steps:
	uv run python utils/steps.py $(CHAPTER)

# --no-skew-protection keeps open tabs working after a server restart.
notebook:
	CHAPTER=$(CHAPTER) uv run marimo edit notebooks/chapter.py --port $(PORT) --no-skew-protection

# ---------------------------------------------------------------------------
# Website. Each page embeds its notebook, exported to run in the browser.
# ---------------------------------------------------------------------------
BOOK_HTML := book/_build/html
EMBEDS    := $(addprefix book/embed/,$(addsuffix .html,$(CHAPTERS)))

# Builds the site with mystmd, copies in the embeds, adds BASE_URL to the
# iframe links (MyST leaves them unprefixed) and writes SITE_URL into
# sitemap.xml and robots.txt. Every page's preview image is set to social.png by
# its full address, because sites that show link previews ignore relative ones.
# Old output is removed first because mystmd does not delete images from earlier
# builds. --strict stops the build on an error such as a missing image.
build: $(EMBEDS) book/gifs/.stamp
	rm -rf $(BOOK_HTML) book/_build/site
	cd book && BASE_URL=$(BASE_URL) npx --yes mystmd@1.9.1 build --html --strict
	mkdir -p $(BOOK_HTML)
	cp -R book/embed $(BOOK_HTML)/
	find $(BOOK_HTML) -path '$(BOOK_HTML)/embed' -prune -o \
		\( -name '*.html' -o -name '*.json' \) -type f -print0 \
		| xargs -0 perl -pi -e 's|"/embed/|"$(BASE_URL)/embed/|g'
	perl -pi -e 's|http://localhost:3000|$(SITE_URL)|g' \
		$(BOOK_HTML)/sitemap.xml $(BOOK_HTML)/robots.txt
	cp book/banner_dark.png book/social.png $(BOOK_HTML)/
	find $(BOOK_HTML) -path '$(BOOK_HTML)/embed' -prune -o -name '*.html' -type f -print0 \
		| xargs -0 perl -pi -e 's{(<meta (?:name="image"|property="og:image") content=")[^"]*}{$$1$(SITE_URL)/social.png}g'

# Export the notebook once per chapter, which packs algoviz/ with it, and merge the shared marimo
# assets into book/embed/ so all pages use one copy. The page itself becomes
# book/embed/<name>.html, with utils/loading.html added before </body>; the
# export's Markdown file is skipped.
# --no-sandbox: use the marimo pinned in uv.lock.
# The export runs in build/standalone/, where it looks for css_file.
book/embed/%.html: algoviz/chapters/%.py notebooks/chapter.py $(ALGOVIZ) algoviz/notebook.css $(PSEUDOCODE) utils/bundle_wasm.py utils/loading.html uv.lock
	uv run python utils/bundle_wasm.py $* -o build/standalone
	cd build/standalone && uv run marimo export html-wasm $*.py \
		-o $(BUILD)/wasm/$* --mode run --no-show-code --no-sandbox -f
	mkdir -p book/embed
	rsync -a --exclude index.html --exclude '*.md' build/wasm/$*/ book/embed/
	perl -0pe 'BEGIN { local $$/; open my $$f, "<", "utils/loading.html" or die; $$o = <$$f> } s|</body>|$$o</body>| or die "no </body> in $$ARGV\n"' \
		build/wasm/$*/index.html > $@

# Landing-page GIFs.
book/gifs/.stamp: $(ALGOVIZ) $(PSEUDOCODE) utils/make_gifs.py uv.lock
	uv run python utils/make_gifs.py -o book/gifs
	@touch $@

# Redraws book/banner.png, banner_dark.png and social.png. Not part of the build:
# the images are kept in git, because Linux usually lacks their font (Georgia).
banner:
	uv run python utils/make_banner.py

# Port 3000 in mystmd's output is its build server, not the site.
dev: build
	@echo
	@echo "  Site: http://localhost:$(BOOK_PORT)   (ignore mystmd's :3000, that was the build)"
	@echo
	python3 -m http.server $(BOOK_PORT) --directory $(BOOK_HTML)

# ---------------------------------------------------------------------------
clean:
	rm -rf $(BUILD) book/_build book/embed book/gifs
