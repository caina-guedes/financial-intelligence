def print_collection_result(result):
    print(f"Fonte {result.source_id}:", end=" ")

    if result.status != "success":
        print("falha na coleta.")
        print(f"Motivo: {result.error_message}")
        return

    if result.not_modified:
        print("feed sem modificações.")
        return

    print("coleta concluída.")
    print(f"Notícias encontradas: {result.items_found}")
    print(f"Notícias novas:       {result.items_new}")
    print(f"Notícias duplicadas:  {result.items_duplicate}")
    print(f"Notícias ignoradas:   {result.items_ignored}")
