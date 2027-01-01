from datetime import UTC, datetime, timedelta
from time import sleep

from sqlalchemy import select

from cli_output import print_collection_result
from collectors.rss.service import collect_source
from database.models import Source
from database.session import get_session


def normalize_datetime(value: datetime) -> datetime:
    """Interpreta datas sem fuso do SQLite como UTC."""

    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


def is_source_due(
    last_checked_at: datetime | None,
    polling_interval_seconds: int,
    now: datetime,
) -> bool:
    """Verifica se chegou o momento de consultar uma fonte."""

    if last_checked_at is None:
        return True

    last_check = normalize_datetime(last_checked_at)
    current_time = normalize_datetime(now)

    interval = max(1, polling_interval_seconds)

    return current_time >= (last_check + timedelta(seconds=interval))


def get_due_sources(now: datetime | None = None) -> list[int]:
    """Retorna os IDs das fontes RSS ativas que precisam de coleta."""

    if now is None:
        now = datetime.now(UTC)

    with get_session() as session:
        sources = session.scalars(
            select(Source)
            .where(
                Source.is_active.is_(True),
                Source.connector_type == "rss",
            )
            .order_by(Source.id)
        ).all()

        due_ids = [
            source.id
            for source in sources
            if is_source_due(
                source.last_checked_at,
                source.polling_interval_seconds,
                now,
            )
        ]

    return due_ids


def run_scheduler_once() -> tuple[int, int]:
    """Executa uma rodada de coleta das fontes que estão vencidas."""

    due_sources = get_due_sources()

    if not due_sources:
        return 0, 0

    successes = 0
    failures = 0

    for source_id in due_sources:
        print(f"\nConsultando fonte {source_id}...")

        try:
            result = collect_source(source_id)
            if result.status == "success":
                successes += 1
            else:
                failures += 1

            print_collection_result(result)

        except Exception as exc:
            failures += 1

            print(f"Erro inesperado na fonte {source_id}: {exc}")

    return successes, failures


def run_scheduler(check_interval_seconds: int = 15):
    """Mantém o agendador em execução contínua."""

    if check_interval_seconds < 1:
        raise ValueError("O intervalo de verificação precisa ser positivo.")

    print("Financial Intelligence - Agendador iniciado.")
    print(f"Verificação a cada {check_interval_seconds} segundo(s).")
    print("Pressione Ctrl+C para encerrar.\n")

    try:
        while True:
            now = datetime.now(UTC)
            print(f"\nVerificando fontes: {now.strftime('%d/%m/%Y %H:%M:%S UTC')}")

            successes, failures = run_scheduler_once()

            if successes or failures:
                print(f"Resumo: {successes} sucesso(s), {failures} falha(s).")
            else:
                print("Nenhuma fonte precisa ser consultada.")

            sleep(check_interval_seconds)

    except KeyboardInterrupt:
        print("\nAgendador encerrado pelo usuário.")
