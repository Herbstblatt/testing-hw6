from typing import Optional, Union

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    _REGISTER_ERROR_CODES = (
        OperationResponse.NULL_ARGUMENT,
        OperationResponse.ALREADY_INITIATED,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.CONNECTION_ERROR,
    )
    _LOGIN_ERROR_CODES = (
        OperationResponse.NULL_ARGUMENT,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.ALREADY_LOGGED,
        OperationResponse.NO_USER_INCORRECT_PASSWORD,
    )
    _LOGOUT_ERROR_CODES = (
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.NULL_ARGUMENT,
        OperationResponse.NOT_LOGGED,
        OperationResponse.INCORRECT_SESSION,
        OperationResponse.CONNECTION_ERROR,
    )

    def __init__(
        self,
        auth_source: Union[str, IAuthorizationSource],
        data_source: Optional[IAccountDataSource],
    ) -> None:
        if isinstance(auth_source, str):
            api_client = ApiClient(auth_source)
            self.account_manager = AccountManager(api_client, api_client)
            return
        if data_source is None:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.account_manager = AccountManager(auth_source, data_source)

    def register(self, login: str, password: str) -> Optional[Account]:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            for exception in self.account_manager.get_exceptions()[size:]:
                if exception.response.code in self._REGISTER_ERROR_CODES:
                    raise exception
                print(exception)
        return account

    def login(self, login: str, password: str) -> Optional[Account]:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            for exception in self.account_manager.get_exceptions()[size:]:
                if exception.response.code in self._LOGIN_ERROR_CODES:
                    raise exception
                print(exception)
        return account

    def logout(self, account: Optional[Account]) -> bool:
        size = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            for exception in self.account_manager.get_exceptions()[size:]:
                if exception.response.code in self._LOGOUT_ERROR_CODES:
                    raise exception
                print(exception)
        return result

    @staticmethod
    def get_balance(account: Account) -> float:
        response = account.get_balance()
        if response.code == OperationResponse.SUCCEED:
            return response.body
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        response = account.withdraw(amount)
        if response.code == OperationResponse.SUCCEED:
            return response.body
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        response = account.deposit(amount)
        if response.code == OperationResponse.SUCCEED:
            return response.body
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)
