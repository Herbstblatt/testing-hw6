from __future__ import annotations

import base64
from io import BytesIO
from typing import Any

from javaobj import load


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: OperationResponse
    INCORRECT_SESSION_RESPONSE: OperationResponse
    CONNECTION_ERROR_RESPONSE: OperationResponse

    def __init__(self, code: int, body: Any = None) -> None:
        self.code = code
        self.body = body

    @classmethod
    def from_string(cls, string: str) -> OperationResponse:
        try:
            return cls._parse_string(string)
        except Exception:
            return OperationResponse(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse_string(cls, string: str) -> OperationResponse:
        separator = string.find("|")
        if separator == -1:
            code = int(string)
            if code >= 0:
                return OperationResponse(code, None)
            return OperationResponse(cls.UNDEFINED_ERROR, string)

        code = int(string[:separator])
        start = separator + 1
        rest = string[start:]
        separator = rest.find("|")
        mode = int(rest[:separator])
        start = separator + 1
        body = rest[start:]

        if mode == 1:
            return OperationResponse(code, body)
        if mode == 2:
            return OperationResponse(code, cls._response_from_string(body))
        if mode == 3:
            return OperationResponse(code, cls.from_string(body))
        return OperationResponse(cls.UNDEFINED_ERROR, string)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        sb = self.code_to_error_message(self.code)
        if self.body is not None:
            sb += f"[{self.body}]"
        return sb

    @staticmethod
    def _response_from_string(string: str) -> Any:
        try:
            data = base64.b64decode(string)
            file_like = BytesIO(data)
            java_obj = load(file_like)
            return java_obj.value
        except Exception as exc:
            raise RuntimeError(f"Deserialization error: {exc}") from exc


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(
    OperationResponse.NOT_LOGGED, None
)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION, None
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR, None
)
