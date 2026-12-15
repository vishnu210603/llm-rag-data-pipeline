class GatewayUnavailable(RuntimeError):
    """Provider cooldown exceeds the request's remaining wait budget."""
