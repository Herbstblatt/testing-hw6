from collections import deque
from threading import Lock
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    _REGISTER_ERROR_CODES = (
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.INCORRECT_RESPONSE,
        OperationResponse.ALREADY_LOGGED,
    )
    _LOGIN_ERROR_CODES = (
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.NO_USER_INCORRECT_PASSWORD,
        OperationResponse.INCORRECT_RESPONSE,
        OperationResponse.ALREADY_LOGGED,
    )
    _LOGOUT_ERROR_CODES = (
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.NOT_LOGGED,
        OperationResponse.INCORRECT_SESSION,
        OperationResponse.INCORRECT_RESPONSE,
    )
    _LOGOUT_RESPONSE_CODES = (
        OperationResponse.SUCCEED,
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.NOT_LOGGED,
        OperationResponse.INCORRECT_SESSION,
    )

    def __init__(
        self, serv: IAuthorizationSource, server_accounts_data: IAccountDataSource
    ) -> None:
        self.server_auth_data: Optional[IAuthorizationSource] = None
        self.server_accounts_data: Optional[IAccountDataSource] = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str) -> str:
        return f"encoded_{password}"

    def init(
        self, auth_source: IAuthorizationSource, data_source: IAccountDataSource
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(
                OperationResponse(code=OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account:
                self.register_exception(
                    OperationException(
                        OperationResponse(code=OperationResponse.ALREADY_INITIATED)
                    )
                )
                return None

            hashed = self.get_encoded_password(password)
            response = self.call_register(login, hashed)
            if response.code == OperationResponse.SUCCEED:
                account = response.body
                self.active_accounts[login] = account
                return account

            self.register_exception(
                self._to_exception(response, self._REGISTER_ERROR_CODES)
            )
            return None

    def login(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account:
                self.register_exception(
                    OperationException(
                        OperationResponse(
                            code=OperationResponse.ALREADY_LOGGED,
                            body=active_account.active_session,
                        )
                    )
                )
                return None

            hashed = self.get_encoded_password(password)
            response = self.call_login(login, hashed)
            if response.code == OperationResponse.SUCCEED:
                account = response.body
                self.active_accounts[login] = account
                return account

            self.register_exception(
                self._to_exception(response, self._LOGIN_ERROR_CODES)
            )
            return None

    def call_register(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse(code=OperationResponse.CONNECTION_ERROR)
        response = auth_source.register(login, password)
        return self._build_login_response(
            response,
            login,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.ALREADY_INITIATED,
            ),
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse(code=OperationResponse.CONNECTION_ERROR)
        response = auth_source.login(login, password)
        return self._build_login_response(
            response,
            login,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def _build_login_response(
        self, response: OperationResponse, login: str, recognized_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code == OperationResponse.SUCCEED:
            answer = response.body
            data_source = self.server_accounts_data
            if data_source is not None and isinstance(answer, int):
                account = Account(login)
                account.active_session = answer
                account.init_data_storage(data_source)
                return OperationResponse(code=OperationResponse.SUCCEED, body=account)
            return OperationResponse(
                code=OperationResponse.INCORRECT_RESPONSE, body=response
            )
        if response.code in recognized_codes:
            return response
        return OperationResponse(
            code=OperationResponse.INCORRECT_RESPONSE, body=response
        )

    def call_logout(self, account: Account) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse(code=OperationResponse.CONNECTION_ERROR)
        session = account.get_active_session()
        if not session:
            return OperationResponse(code=OperationResponse.NOT_LOGGED)
        response = auth_source.logout(account.get_login(), session)
        if response.code in self._LOGOUT_RESPONSE_CODES:
            return response
        return OperationResponse(
            code=OperationResponse.INCORRECT_RESPONSE, body=response
        )

    def logout(self, account: Optional[Account]) -> bool:
        if not account or not account.get_login():
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return False

        active_account = self.active_accounts.get(account.get_login())
        if not active_account:
            self.register_exception(
                OperationException(OperationResponse(code=OperationResponse.NOT_LOGGED))
            )
            return False

        response = self.call_logout(active_account)
        if response.code == OperationResponse.SUCCEED:
            del self.active_accounts[account.get_login()]
            return True

        self.register_exception(self._to_exception(response, self._LOGOUT_ERROR_CODES))
        return False

    @staticmethod
    def _to_exception(
        response: OperationResponse, recognized_codes: tuple[int, ...]
    ) -> OperationException:
        if response.code in recognized_codes:
            return OperationException(response)
        return OperationException(
            OperationResponse(code=OperationResponse.INCORRECT_RESPONSE, body=response)
        )

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
