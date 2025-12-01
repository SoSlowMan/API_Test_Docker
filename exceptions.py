class WalletAPIError(Exception):
    def __init__(self, message, status_code=500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class InvalidWalletIDError(WalletAPIError):
    def __init__(self, wallet_id):
        message = f"Invalid wallet ID: {wallet_id}. Must be numeric."
        super().__init__(message, 400)


class WalletNotFoundError(WalletAPIError):
    def __init__(self, wallet_id):
        message = f"Wallet with ID {wallet_id} not found."
        super().__init__(message, 404)


class InvalidOperationTypeError(WalletAPIError):
    def __init__(self, operation_type):
        message = f"Invalid operation type: {operation_type}. Must be 'DEPOSIT' or 'WITHDRAW'."
        super().__init__(message, 400)


class InvalidAmountError(WalletAPIError):
    def __init__(self, amount):
        message = f"Invalid amount: {amount}. Must be a positive number."
        super().__init__(message, 400)


class InsufficientFundsError(WalletAPIError):
    def __init__(self, wallet_id, current_balance, requested_amount):
        message = f"Insufficient funds in wallet {wallet_id}. " \
                  f"Current balance: {current_balance}, " \
                  f"Requested: {requested_amount}"
        super().__init__(message, 400)


class InvalidJSONError(WalletAPIError):
    def __init__(self, message="Invalid JSON data or missing required fields"):
        super().__init__(message, 400)


class DatabaseError(WalletAPIError):
    def __init__(self, message="Database error"):
        super().__init__(message, 500)


class TransactionConflictError(WalletAPIError):
    def __init__(self):
        message = "Transaction conflict occurred. Please try again."
        super().__init__(message, 409)