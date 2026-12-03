# torch CPU, torchvision e comando de testes

**Escopo:** `robocar/requirements.txt`, `robocar/README.md` (seções Instalação e Testes), `robocar/tests/test_signs_runtime.py`, `robocar/.venv/`.

- `torch` e `torchvision` têm de vir do mesmo índice. Instale `torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu` antes de `-r requirements.txt`.
- Se `torchvision` vier do PyPI (build CUDA), os testes de placa falham com `operator torchvision::nms does not exist`. Correção: `pip install --force-reinstall --no-deps torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu`.
- O `python3` do sistema não tem torch. Os testes de placa falham nele (28 de 29 passam). Use sempre `.venv/bin/python -m pytest -q`.
- Para não criar `__pycache__` e `.pytest_cache` dentro de `robocar/`, rode com `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider`. Esses arquivos entram na contagem de arquivos do ciclo.
- A primeira importação de `ultralytics` cria `~/.config/Ultralytics/settings.json`, fora do repositório.
