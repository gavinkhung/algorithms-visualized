# Algorithms Visualized

Live site: <https://algorithms-visualized.com>

[![Scrolling through the home page of Algorithms Visualized](gifs/home.gif)](https://algorithms-visualized.com)

Install Homebrew, uv and Node.js:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

brew install uv node
```

## Quick start

```bash
git clone https://github.com/gavinkhung/algorithms-visualized.git
cd algorithms-visualized

# install the packages
uv sync

make help
```

Build the website and serve it at <http://localhost:8000>:

```bash
make dev
```

Open a chapter in marimo's editor (at <http://localhost:2720>):

```bash
make notebook CHAPTER=array_sorting
```

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to add to the site and check your work.
