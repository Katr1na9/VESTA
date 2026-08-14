class R1ContractError(ValueError):
    def __init__(self, diagnostic_code: str, field_path: str | None = None):
        self.diagnostic_code = diagnostic_code
        self.field_path = field_path
        super().__init__(diagnostic_code if field_path is None else f"{diagnostic_code}:{field_path}")

