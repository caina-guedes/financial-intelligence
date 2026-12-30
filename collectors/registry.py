class CollectorRegistry:
    def __init__(self):
        self._collectors = {}

    def register(self, connector_type: str, collector):
        if connector_type in self._collectors:
            raise ValueError(f"Conector já registrado: {connector_type}")

        self._collectors[connector_type] = collector

    def get(self, connector_type: str):
        try:
            return self._collectors[connector_type]
        except KeyError:
            raise ValueError(
                f"Tipo de conector desconhecido: {connector_type}"
            ) from None

    def available(self):
        return list(self._collectors.keys())
