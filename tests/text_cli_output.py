from types import SimpleNamespace

from cli_output import print_collection_result


def test_prints_all_collection_statistics(capsys):
    result = SimpleNamespace(
        source_id=2,
        status="success",
        not_modified=False,
        items_found=10,
        items_new=4,
        items_duplicate=4,
        items_ignored=2,
        error_message=None,
    )

    print_collection_result(result)

    output = capsys.readouterr().out

    assert "Fonte 2: coleta concluída." in output
    assert "Notícias encontradas: 10" in output
    assert "Notícias novas:       4" in output
    assert "Notícias duplicadas:  4" in output
    assert "Notícias ignoradas:   2" in output


def test_prints_not_modified_message(capsys):
    result = SimpleNamespace(
        source_id=2,
        status="success",
        not_modified=True,
        items_found=0,
        items_new=0,
        items_duplicate=0,
        items_ignored=0,
        error_message=None,
    )

    print_collection_result(result)

    output = capsys.readouterr().out

    assert "Fonte 2: feed sem modificações." in output
    assert "Notícias encontradas" not in output


def test_prints_collection_error(capsys):
    result = SimpleNamespace(
        source_id=2,
        status="error",
        not_modified=False,
        items_found=0,
        items_new=0,
        items_duplicate=0,
        items_ignored=0,
        error_message="Falha de conexão",
    )

    print_collection_result(result)

    output = capsys.readouterr().out

    assert "Fonte 2: falha na coleta." in output
    assert "Motivo: Falha de conexão" in output
