import argparse

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cli_output import print_collection_result
from collectors.rss.parser import normalize_url
from collectors.rss.service import collect_source
from database.models import Source
from database.session import get_session
from scheduler.runner import run_scheduler


def add_source(args):
    url = normalize_url(args.url)

    if not url:
        print("Erro: URL do feed inválida.")
        return 1

    homepage = None

    if args.homepage:
        homepage = normalize_url(args.homepage)

        if not homepage:
            print("Erro: URL do site inválida.")
            return 1

    with get_session() as session:
        existing = session.scalar(select(Source).where(Source.feed_url == url))

        if existing:
            print(f"Essa fonte já está cadastrada (ID: {existing.id}).")
            return 1

        source = Source(
            name=args.name.strip(),
            feed_url=url,
            homepage_url=homepage,
            connector_type="rss",
            language=args.language,
            polling_interval_seconds=args.interval,
        )

        session.add(source)

        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            print("Erro: não foi possível cadastrar a fonte.")
            return 1

        print("Fonte cadastrada com sucesso.")
        print(f"ID: {source.id}")
        print(f"Nome: {source.name}")
        print(f"Feed: {source.feed_url}")

    return 0


def list_sources(args):
    with get_session() as session:
        sources = session.scalars(select(Source).order_by(Source.name)).all()

        if not sources:
            print("Nenhuma fonte cadastrada.")
            return 0

        print("\nFONTES CADASTRADAS")
        print("-" * 75)

        for source in sources:
            status = "ATIVA" if source.is_active else "INATIVA"

            last_check = (
                source.last_checked_at.strftime("%d/%m/%Y %H:%M")
                if source.last_checked_at
                else "Nunca"
            )

            print(f"ID: {source.id} | {status}")
            print(f"Nome: {source.name}")
            print(f"Tipo: {source.connector_type}")
            print(f"Feed: {source.feed_url}")
            print(f"Intervalo: {source.polling_interval_seconds} segundos")
            print(f"Última coleta: {last_check}")
            print("-" * 75)

    return 0


def run_collection(source_id):
    try:
        result = collect_source(source_id)
    except ValueError as exc:
        print(f"Erro: {exc}")
        return 1

    print_collection_result(result)

    return 0 if result.status == "success" else 1


def collect_all(args):
    with get_session() as session:
        source_ids = session.scalars(
            select(Source.id)
            .where(
                Source.is_active.is_(True),
                Source.connector_type == "rss",
            )
            .order_by(Source.id)
        ).all()

    if not source_ids:
        print("Não há fontes RSS ativas para coletar.")
        return 0

    print(f"Iniciando coleta de {len(source_ids)} fonte(s).\n")

    successes = 0
    failures = 0

    for source_id in source_ids:
        result_code = run_collection(source_id)

        if result_code == 0:
            successes += 1
        else:
            failures += 1

        print()

    print("RESUMO DA COLETA")
    print(f"Fontes processadas: {len(source_ids)}")
    print(f"Sucessos: {successes}")
    print(f"Falhas: {failures}")

    return 1 if failures else 0


def set_source_active(args):
    with get_session() as session:
        source = session.get(Source, args.source_id)

        if source is None:
            print(f"Fonte não encontrada: {args.source_id}")
            return 1

        source.is_active = args.active
        session.commit()

        status = "ativada" if args.active else "desativada"

        print(f"Fonte {source.id} ({source.name}) {status}.")

    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Financial Intelligence - Sistema de coleta"
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    source_parser = commands.add_parser(
        "source",
        help="Gerenciar fontes de informação",
    )

    source_commands = source_parser.add_subparsers(
        dest="source_command",
        required=True,
    )

    add_parser = source_commands.add_parser(
        "add",
        help="Cadastrar uma fonte RSS",
    )

    add_parser.add_argument("--name", required=True)
    add_parser.add_argument("--url", required=True)
    add_parser.add_argument("--homepage")
    add_parser.add_argument("--language", default="pt-BR")
    add_parser.add_argument(
        "--interval",
        type=int,
        default=300,
    )
    add_parser.set_defaults(func=add_source)

    list_parser = source_commands.add_parser(
        "list",
        help="Listar fontes cadastradas",
    )
    list_parser.set_defaults(func=list_sources)

    disable_parser = source_commands.add_parser(
        "disable",
        help="Desativar uma fonte",
    )
    disable_parser.add_argument("source_id", type=int)
    disable_parser.set_defaults(
        func=lambda args: set_source_active(
            argparse.Namespace(
                source_id=args.source_id,
                active=False,
            )
        )
    )

    enable_parser = source_commands.add_parser(
        "enable",
        help="Ativar uma fonte",
    )
    enable_parser.add_argument("source_id", type=int)
    enable_parser.set_defaults(
        func=lambda args: set_source_active(
            argparse.Namespace(
                source_id=args.source_id,
                active=True,
            )
        )
    )

    collect_parser = commands.add_parser(
        "collect",
        help="Coletar uma fonte pelo ID",
    )
    collect_parser.add_argument("source_id", type=int)
    collect_parser.set_defaults(func=lambda args: run_collection(args.source_id))

    collect_all_parser = commands.add_parser(
        "collect-all",
        help="Coletar todas as fontes RSS ativas",
    )
    collect_all_parser.set_defaults(func=collect_all)

    scheduler_parser = commands.add_parser(
        "run-scheduler",
        help="Iniciar o agendador automático de coletas",
    )

    scheduler_parser.add_argument(
        "--check-interval",
        type=int,
        default=15,
        help="Intervalo de verificação em segundos (padrão: 15)",
    )

    scheduler_parser.set_defaults(func=lambda args: run_scheduler(args.check_interval))

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
