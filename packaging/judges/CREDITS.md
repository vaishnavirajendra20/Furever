# Furever judge distribution

The local Windows runtime consists of a prebuilt React/TypeScript/Vite website, FastAPI,
SQLAlchemy/Alembic, PyTorch/torchvision, Transformers/timm and the imaging/scientific
dependencies declared under app/backend/pyproject.toml. app/frontend/package-lock.json
records the frontend dependency tree. tools/constraints.txt records the dependency
versions used as the packaging baseline; it is not a claim of clinical performance.

The package includes the original trained ConvNeXt checkpoint, identified by its SHA-256
in package-manifest.json. Dataset/model source and usage boundaries are documented in
app/MODEL_CARD.md, app/DATASET_CARD.md and app/docs/SHARED_DATASETS.md. No training photos,
private pet media, account databases or credentials are distributed. Packaging the trained
checkpoint here is intentional; model binaries must not be committed to the source Git tree.

Setup obtains Python from python.org, the Microsoft runtime from Microsoft's download
service, PyTorch wheels from download.pytorch.org, application packages from PyPI, model
assets from the existing Hugging Face/RapidOCR loaders, and Ollama from its official GitHub
release when no installed runtime exists. Python/Microsoft installers require a valid
Authenticode signature; package files and the bundled checkpoint have a recorded SHA-256.
Ollama release digests are checked when supplied by the official release API.

Assistant models: qwen2.5:3b-instruct-q4_K_M and nomic-embed-text. Model terms are provided
by their publishers; review them with the dependency notices for any public redistribution.
Official setup references: https://docs.ollama.com/windows,
https://www.python.org/downloads/release/python-31210/ and
https://pytorch.org/get-started/previous-versions/.

AI assistance was used for coding, debugging, audit and documentation. Human project
contributors remain responsible for the submission and should disclose their personal
contributions and pre-existing work on Devpost. This package does not invent that statement.
