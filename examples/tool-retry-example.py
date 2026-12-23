"""도구 호출을 위한 제한된 재시도 정책. 데모 출력은 결정론적이다."""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar


T = TypeVar("T")


class TransientToolError(RuntimeError):
    """타임아웃이나 속도 제한 같은 일시적 실패."""


class ValidationToolError(ValueError):
    """유효하지 않은 입력으로 인한 영구적 실패."""


def call_with_retry(
    operation: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    jitter: Callable[[float], float] = lambda delay: delay,
    on_retry: Callable[[float, Exception], None] | None = None,
) -> T:
    """일시적 실패는 재시도하고 영구적 실패는 즉시 드러낸다.

    멱등한 작업이나 멱등성 키로 보호되는 변경 작업만 재시도해야 한다.
    이 예제는 실제로 대기하지 않고 ``on_retry``로 지연 시간을 보고한다.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except ValidationToolError:
            raise
        except TransientToolError as error:
            if attempt == max_attempts:
                raise
            delay = jitter(base_delay * (2 ** (attempt - 1)))
            if on_retry is not None:
                on_retry(delay, error)

    raise RuntimeError("unreachable")


def main() -> None:
    attempts = 0

    def flaky_weather_lookup() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise TransientToolError("weather API timed out")
        return "Weather lookup succeeded"

    result = call_with_retry(
        flaky_weather_lookup,
        on_retry=lambda delay, error: print(f"Retrying in {delay:.1f}s: {error}"),
    )
    print(result)
    print(f"Attempts: {attempts}")


if __name__ == "__main__":
    main()
