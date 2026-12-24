"""Кампания: сколько ярусов и какие из них загружаются из файлов."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


class CampaignError(ValueError):
    """Некорректный файл кампании."""


@dataclass(frozen=True, slots=True)
class Campaign:
    """Описание забега.

    Attributes:
        depths: Число ярусов; на последнем лежит Каменная Печать.
        files: Файлы уровней для ярусов, которые не генерируются.
    """

    depths: int
    files: dict[int, Path]

    def file_for(self, depth: int) -> Path | None:
        """Файл уровня для яруса или ``None``, если ярус генерируется."""
        return self.files.get(depth)

    @classmethod
    def load(cls, path: Path) -> "Campaign":
        """Читает ``campaign.toml``; пути файлов уровней — относительно его каталога.

        Raises:
            CampaignError: Файла нет или он некорректен.
        """
        try:
            with path.open("rb") as file:
                data = tomllib.load(file)
        except FileNotFoundError:
            raise CampaignError(f"не найден файл кампании {path}") from None
        except tomllib.TOMLDecodeError as error:
            raise CampaignError(f"{path}: {error}") from error
        depths = data.get("depths")
        if not isinstance(depths, int) or isinstance(depths, bool) or depths < 1:
            raise CampaignError(f"{path}: 'depths' должно быть положительным целым")
        files: dict[int, Path] = {}
        for key, name in data.get("files", {}).items():
            if not key.isdigit() or not 1 <= int(key) <= depths or not isinstance(name, str):
                raise CampaignError(f"{path}: неверная запись files.{key}")
            files[int(key)] = path.parent / name
        return cls(depths, files)
