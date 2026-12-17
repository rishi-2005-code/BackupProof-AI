"""Rebuild the ignored SAM package from the checked-out simulation source."""
import ast
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[2]

def stage_package(target):
    # Copy only required project source; never the virtual environment, secrets, or data.
    pending = ['backend.engine.simulation', 'backend.engine.digital_twin']
    seen = set()
    vendor = set()
    while pending:
        module = pending.pop()
        if module in seen:
            continue
        seen.add(module)
        relative = Path(*module.split('.')).with_suffix('.py')
        source = ROOT / relative
        if not source.is_file():
            raise RuntimeError(f'Missing module: {source}')
        text = source.read_text()
        tree = ast.parse(text)
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    # Resolve relative imports in engine modules.
                    base = module.split('.')[:-node.level]
                    if node.module:
                        names = ['.'.join(base + node.module.split('.'))]
                    else:
                        names = ['.'.join(base+[a.name]) for a in node.names]
                elif node.module:
                    names = [node.module]
            for name in names:
                top = name.split('.')[0]
                if name.startswith('backend.'):
                    pending.append(name)
                elif top == 'networkx':
                    vendor.add(top)
                elif top not in sys.stdlib_module_names:
                    raise RuntimeError(f'Unexpected dependency {name}; no incomplete Lambda package installed.')
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text)
        for parent in [target/'backend', target/'backend/engine']:
            (parent/'__init__.py').touch(exist_ok=True)
    for name in vendor:
        spec = importlib.util.find_spec(name)
        if not spec or not spec.submodule_search_locations:
            raise RuntimeError(f'Missing dependency: {name}')
        shutil.copytree(next(iter(spec.submodule_search_locations)), target/name,
                        ignore=shutil.ignore_patterns('__pycache__', 'tests', '*.pyc'))
    (target/'handler.py').write_text((ROOT/'infrastructure/serverless/handler.py').read_text())
    # Check the isolated staged package, not the checkout or venv dependencies.
    subprocess.run([sys.executable, '-S', '-c', 'from handler import lambda_handler; assert lambda_handler({}, None)["statusCode"] == 200'], cwd=target, check=True)

if __name__ == '__main__':
    base = ROOT/'infrastructure/serverless/.aws-sam'
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='stage-', dir=base) as folder:
        target = Path(folder)/'package'
        target.mkdir()
        stage_package(target)
        package = base/'local-package'
        backup = Path(folder)/'previous'
        if package.exists():
            package.rename(backup)
        try:
            target.rename(package)
        except BaseException:
            if backup.exists():
                backup.rename(package)
            raise
    print('SAM local package rebuilt successfully.')
