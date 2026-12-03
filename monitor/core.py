import os
import platform
import shutil
from datetime import datetime
from pathlib import Path

try:
    import psutil
except ImportError:
    psutil = None


def _bytes_para_gb(valor: int) -> float:
    return round(valor / (1024 ** 3), 2)


def _ler_meminfo_linux() -> dict | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.exists():
        return None
    try:
        dados = {}
        for linha in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            partes = linha.split(":")
            if len(partes) == 2:
                chave = partes[0].strip()
                valor_kb = int(partes[1].strip().split()[0])
                dados[chave] = valor_kb * 1024
        total = dados.get("MemTotal")
        disponivel = dados.get("MemAvailable", dados.get("MemFree"))
        if total and disponivel is not None:
            usada = max(0, total - disponivel)
            return {
                "total_gb": _bytes_para_gb(total),
                "usada_gb": _bytes_para_gb(usada),
                "percentual": round((usada / total) * 100, 1),
            }
    except Exception:
        return None
    return None


def coletar_diagnostico(caminho_disco: str = ".") -> dict:
    info_sistema = {
        "data_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sistema": platform.system(),
        "release": platform.release(),
        "arquitetura": platform.machine(),
        "python": platform.python_version(),
    }

    cpu_nucleos = os.cpu_count() or 1
    cpu_uso = None
    if psutil:
        try:
            cpu_uso = psutil.cpu_percent(interval=0.5)
        except Exception:
            cpu_uso = None

    ram = {"total_gb": None, "usada_gb": None, "percentual": None}
    if psutil:
        try:
            mem = psutil.virtual_memory()
            ram = {
                "total_gb": _bytes_para_gb(mem.total),
                "usada_gb": _bytes_para_gb(mem.used),
                "percentual": mem.percent,
            }
        except Exception:
            ram = _ler_meminfo_linux() or ram
    else:
        ram = _ler_meminfo_linux() or ram

    caminho = Path(caminho_disco).resolve()
    uso_disco = shutil.disk_usage(caminho)
    disco = {
        "caminho": str(caminho),
        "total_gb": _bytes_para_gb(uso_disco.total),
        "usado_gb": _bytes_para_gb(uso_disco.used),
        "livre_gb": _bytes_para_gb(uso_disco.free),
        "percentual": round((uso_disco.used / uso_disco.total) * 100, 1),
    }

    rede = {"enviado_mb": None, "recebido_mb": None}
    if psutil:
        try:
            net = psutil.net_io_counters()
            rede = {
                "enviado_mb": round(net.bytes_sent / (1024 ** 2), 2),
                "recebido_mb": round(net.bytes_recv / (1024 ** 2), 2),
            }
        except Exception:
            pass

    return {
        "sistema": info_sistema,
        "cpu": {"nucleos": cpu_nucleos, "uso_percentual": cpu_uso},
        "ram": ram,
        "disco": disco,
        "rede": rede,
    }
