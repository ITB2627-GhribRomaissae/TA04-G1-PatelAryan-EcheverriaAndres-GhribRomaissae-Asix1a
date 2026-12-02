import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, date
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.align import Align
from rich import box

console = Console()

# ARXIU XML
CARPETA = Path(__file__).resolve().parent
ARXIU_XML = CARPETA / "incidencies.xml"


def llegir_incidencies():
    arbre = ET.parse(ARXIU_XML)
    arrel = arbre.getroot()
    incidencies = []

    for incidencia in arrel.findall("incidencia"):
        dades = {}
        for camp in incidencia.findall("camp"):
            nom = camp.get("nom")
            valor = (camp.text or "").strip()
            dades[nom] = valor
        incidencies.append(dades)

    return incidencies


def filtrar_incidencies(incidencies):
    valides = []
    descartades = 0

    camps_obligatoris = [
        "Data de la incidència",
        "Tipus d'incidència",
        "Nivell d'urgència",
        "Ubicació (aula, laboratori, despatx, biblioteca…)",
        "Descripció detallada de la incidència"
    ]
    urgencies_valides = ["Baix", "Mitjà", "Alt"]

    for incidencia in incidencies:
        if any(not incidencia.get(camp, "") for camp in camps_obligatoris):
            descartades += 1
            continue

        try:
            data = datetime.strptime(
                incidencia["Data de la incidència"], "%d/%m/%Y"
            ).date()
        except ValueError:
            descartades += 1
            continue

        if data > date.today() or incidencia["Nivell d'urgència"] not in urgencies_valides:
            descartades += 1
            continue

        valides.append(incidencia)

    return valides, descartades


def construir_panell_barres(titol, dades, color, total_ref, amplada_nom=28, amplada_barra=14):
    """Crea una targeta compacta amb taula i mini-gràfic de barres."""
    taula = Table(
        box=None,
        padding=(0, 1),
        show_header=False,
        expand=True
    )
    taula.add_column("Nom", ratio=3, no_wrap=True)
    taula.add_column("Valor", justify="right", style="bold white", width=4)
    taula.add_column("Pct", justify="right", style="dim", width=6)
    taula.add_column("Barra", width=amplada_barra)

    if not dades:
        taula.add_row("[dim]Sense dades[/dim]", "-", "-", "")
    else:
        max_val = max(v for _, v in dades) or 1
        for nom, valor in dades:
            nom_curt = nom if len(nom) <= amplada_nom else nom[:amplada_nom - 1] + "…"
            pct = (valor / total_ref * 100) if total_ref > 0 else 0
            blocs = int((valor / max_val) * amplada_barra)
            barra = f"[{color}]{'━' * blocs}[/][bright_black]{'─' * (amplada_barra - blocs)}[/]"

            # Colors semàntics per urgència
            estil = "white"
            if nom == "Alt":
                estil = "bold red"
                barra = f"[red]{'━' * blocs}[/][bright_black]{'─' * (amplada_barra - blocs)}[/]"
            elif nom == "Mitjà":
                estil = "bold yellow"
                barra = f"[yellow]{'━' * blocs}[/][bright_black]{'─' * (amplada_barra - blocs)}[/]"
            elif nom == "Baix":
                estil = "bold green"
                barra = f"[green]{'━' * blocs}[/][bright_black]{'─' * (amplada_barra - blocs)}[/]"

            taula.add_row(f"[{estil}]{nom_curt}[/]", str(valor), f"{pct:.0f}%", barra)

    return Panel(
        taula,
        title=f"[bold {color}] {titol} [/]",
        title_align="left",
        border_style="bright_black",
        box=box.ROUNDED,
        padding=(1, 1)
    )


def mostrar_dashboard(incidencies, descartades, total):
    console.clear()

    # CAPÇALERA PRINCIPAL
    titol = Align.center(
        "[bold white]GESTIÓ I ANÀLISI D'INCIDÈNCIES TÈCNIQUES[/bold white]\n"
        "[dim]Resum estadístic i distribució visual dels registres[/dim]"
    )
    console.print(Panel(titol, border_style="cyan", box=box.DOUBLE, padding=(1, 2)))

    if not incidencies:
        console.print(Panel("[yellow]No hi ha incidències vàlides per mostrar.[/yellow]", border_style="yellow"))
        return

    total_valides = len(incidencies)
    pct_valides = (total_valides / total * 100) if total > 0 else 0
    pct_descartades = (descartades / total * 100) if total > 0 else 0

    urgencies = Counter(i["Nivell d'urgència"] for i in incidencies)
    altes = urgencies["Alt"]

    # TARGETES KPI SUPERIOR (4 columnes)
    kpis = [
        Panel(
            Align.center(f"[dim]TOTAL REGISTRES[/dim]\n[bold cyan]{total}[/bold cyan]\n[dim]100% XML[/dim]"),
            border_style="cyan", box=box.ROUNDED, expand=True
        ),
        Panel(
            Align.center(f"[dim]VÀLIDES[/dim]\n[bold green]{total_valides}[/bold green]\n[green]{pct_valides:.1f}%[/green]"),
            border_style="green", box=box.ROUNDED, expand=True
        ),
        Panel(
            Align.center(f"[dim]DESCARTADES[/dim]\n[bold red]{descartades}[/bold red]\n[red]{pct_descartades:.1f}%[/red]"),
            border_style="red", box=box.ROUNDED, expand=True
        ),
        Panel(
            Align.center(f"[dim]URGÈNCIA ALTA[/dim]\n[bold yellow]{altes}[/bold yellow]\n[yellow]{(altes/total_valides*100):.1f}%[/yellow]"),
            border_style="yellow", box=box.ROUNDED, expand=True
        ),
    ]
    console.print(Columns(kpis, equal=True, expand=True))

    # PREPARACIÓ DE DADES
    tipus = Counter(i["Tipus d'incidència"] for i in incidencies).most_common(8)
    dades_urgencia = [
        ("Alt", urgencies["Alt"]),
        ("Mitjà", urgencies["Mitjà"]),
        ("Baix", urgencies["Baix"])
    ]
    ubicacions = Counter(
        i["Ubicació (aula, laboratori, despatx, biblioteca…)"] for i in incidencies
    ).most_common(8)

    grups = Counter(
        i["Curs i grup (alumnat) / Departament o àrea (personal)"]
        for i in incidencies
        if i.get("Curs i grup (alumnat) / Departament o àrea (personal)")
    ).most_common(6)

    camp_afectacio = "La incidència us impedeix desenvolupar la vostra activitat?"
    afectacio = Counter(
        i[camp_afectacio] for i in incidencies if i.get(camp_afectacio)
    ).most_common()

    mesos = Counter()
    for i in incidencies:
        try:
            data = datetime.strptime(i["Data de la incidència"], "%d/%m/%Y")
            mesos[data.strftime("%m/%Y")] += 1
        except (ValueError, KeyError):
            continue
    dades_mensuals = [
        (m, mesos[m]) for m in sorted(mesos, key=lambda x: datetime.strptime(x, "%m/%Y"))
    ]

    # FILA 1: TIPUS + UBICACIONS (Costat a costat)
    p_tipus = construir_panell_barres("TOP TIPUS D'INCIDÈNCIA", tipus, "cyan", total_valides)
    p_ubic = construir_panell_barres("TOP UBICACIONS", ubicacions, "blue", total_valides)
    console.print(Columns([p_tipus, p_ubic], equal=True, expand=True))

    # FILA 2: URGÈNCIA + AFECTACIÓ + EVOLUCIÓ (3 columnes)
    p_urg = construir_panell_barres("URGÈNCIA", dades_urgencia, "red", total_valides, amplada_nom=12, amplada_barra=10)
    p_afec = construir_panell_barres("IMPEDEIX ACTIVITAT?", afectacio, "yellow", total_valides, amplada_nom=14, amplada_barra=10)
    p_mes = construir_panell_barres("EVOLUCIÓ MENSUAL", dades_mensuals, "green", total_valides, amplada_nom=10, amplada_barra=10)
    console.print(Columns([p_urg, p_afec, p_mes], equal=True, expand=True))

    # FILA 3: CURSOS / DEPARTAMENTS
    p_grups = construir_panell_barres("INCIDÈNCIES PER CURS O DEPARTAMENT (TOP 6)", grups, "magenta", total_valides, amplada_nom=45, amplada_barra=25)
    console.print(p_grups)


def main():
    try:
        incidencies = llegir_incidencies()
        valides, descartades = filtrar_incidencies(incidencies)
        mostrar_dashboard(valides, descartades, len(incidencies))
    except FileNotFoundError:
        console.print("[bold red]ERROR:[/bold red] No s'ha trobat incidencies.xml.")
    except ET.ParseError:
        console.print("[bold red]ERROR:[/bold red] El fitxer XML no té un format correcte.")
    except OSError as error:
        console.print(f"[bold red]ERROR:[/bold red] {error}")


if __name__ == "__main__":
    main()
