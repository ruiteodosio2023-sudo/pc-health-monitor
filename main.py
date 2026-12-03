import argparse
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table
from monitor import coletar_diagnostico


def _cor_alerta(percentual: float | None, limite: float) -> str:
    if percentual is None:
        return "dim"
    return "bold red" if percentual >= limite else "green"


def main():
    parser = argparse.ArgumentParser(
        description="Monitor de saude e diagnostico do sistema (CPU, RAM, Disco e Rede)."
    )
    parser.add_argument(
        "-d", "--disco", default=".", help="Caminho da particao/pasta para verificar disco"
    )
    parser.add_argument(
        "-l", "--limite", type=float, default=80.0, help="Limite (%%) para alerta visual"
    )
    parser.add_argument(
        "-e", "--exportar", help="Caminho opcional para salvar relatorio em JSON"
    )
    args = parser.parse_args()

    dados = coletar_diagnostico(args.disco)
    console = Console()

    tabela = Table(title="Diagnostico de Saude do Sistema")
    tabela.add_column("Recurso", style="cyan", no_wrap=True)
    tabela.add_column("Detalhes", style="white")
    tabela.add_column("Status", justify="right")

    sis = dados["sistema"]
    tabela.add_row(
        "Sistema",
        f"{sis['sistema']} {sis['release']} ({sis['arquitetura']}) | Python {sis['python']}",
        "OK",
    )

    cpu_uso = dados["cpu"]["uso_percentual"]
    cpu_txt = f"{cpu_uso}%" if cpu_uso is not None else "Restrito no ambiente"
    cor_cpu = _cor_alerta(cpu_uso, args.limite)
    tabela.add_row(
        "CPU",
        f"Nucleos logicos: {dados['cpu']['nucleos']}",
        f"[{cor_cpu}]{cpu_txt}[/{cor_cpu}]",
    )

    ram = dados["ram"]
    if ram["percentual"] is not None:
        cor_ram = _cor_alerta(ram["percentual"], args.limite)
        tabela.add_row(
            "Memoria RAM",
            f"{ram['usada_gb']} GB / {ram['total_gb']} GB",
            f"[{cor_ram}]{ram['percentual']}%[/{cor_ram}]",
        )
    else:
        tabela.add_row("Memoria RAM", "Acesso restrito pelo SO", "[dim]N/D[/dim]")

    disco = dados["disco"]
    cor_disco = _cor_alerta(disco["percentual"], args.limite)
    tabela.add_row(
        "Disco",
        f"{disco['usado_gb']} GB usados / {disco['total_gb']} GB ({disco['livre_gb']} GB livres)",
        f"[{cor_disco}]{disco['percentual']}%[/{cor_disco}]",
    )

    rede = dados["rede"]
    if rede["enviado_mb"] is not None:
        tabela.add_row(
            "Rede",
            f"Enviado: {rede['enviado_mb']} MB | Recebido: {rede['recebido_mb']} MB",
            "[green]Ativo[/green]",
        )
    else:
        tabela.add_row("Rede", "Acesso restrito pelo SO", "[dim]N/D[/dim]")

    console.print(tabela)

    if args.exportar:
        destino = Path(args.exportar)
        destino.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")
        console.print(f"[bold green][OK][/bold green] Relatorio salvo em: {destino}")


if __name__ == "__main__":
    main()
