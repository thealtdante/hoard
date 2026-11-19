"""Theme palettes for Hoard (Default + White Mode + 3 custom themes)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    key: str
    name: str
    subtitle: str
    is_light: bool
    is_3d: bool
    bg: str
    window_border: str
    surface: str
    surface_alt: str
    surface_hover: str
    border: str
    border_strong: str
    bevel_top: str
    divider: str
    text: str
    text_muted: str
    text_subtle: str
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_text: str
    logo_top: str
    logo_bottom: str
    logo_mid_3d: str
    logo_deep_3d: str
    logo_dim: str
    backdrop_rgba: tuple[int, int, int, int]
    swatches: tuple[str, str, str]


THEMES: tuple[ThemePalette, ...] = (
    ThemePalette(
        key="default",
        name="Padrão",
        subtitle="Preto minimalista",
        is_light=False,
        is_3d=False,
        bg="#000000",
        window_border="#1E1E1E",
        surface="#070707",
        surface_alt="#0E0E0E",
        surface_hover="#181818",
        border="#1A1A1A",
        border_strong="#323232",
        bevel_top="#1A1A1A",
        divider="#141414",
        text="#F2F2F2",
        text_muted="#8A8A8A",
        text_subtle="#5C5C5C",
        accent="#F2F2F2",
        accent_hover="#FFFFFF",
        accent_pressed="#D8D8D8",
        accent_text="#000000",
        logo_top="#FFFFFF",
        logo_bottom="#ADADAD",
        logo_mid_3d="#454545",
        logo_deep_3d="#1B1B1B",
        logo_dim="#2C2C2C",
        backdrop_rgba=(0, 0, 0, 178),
        swatches=("#000000", "#1A1A1A", "#F2F2F2"),
    ),
    ThemePalette(
        key="whitemode",
        name="White Mode",
        subtitle="Claro de alto contraste",
        is_light=True,
        is_3d=False,
        bg="#FAFAFA",
        window_border="#D6D6D6",
        surface="#FFFFFF",
        surface_alt="#F1F1F1",
        surface_hover="#E6E6E6",
        border="#E2E2E2",
        border_strong="#BDBDBD",
        bevel_top="#E2E2E2",
        divider="#EBEBEB",
        text="#111111",
        text_muted="#555555",
        text_subtle="#7A7A7A",
        accent="#111111",
        accent_hover="#262626",
        accent_pressed="#000000",
        accent_text="#FFFFFF",
        logo_top="#0A0A0A",
        logo_bottom="#262626",
        logo_mid_3d="#B5B5B5",
        logo_deep_3d="#E2E2E2",
        logo_dim="#D4D4D4",
        backdrop_rgba=(0, 0, 0, 88),
        swatches=("#FAFAFA", "#E2E2E2", "#111111"),
    ),
    ThemePalette(
        key="dark_oled_3d",
        name="Dark OLED 3D",
        subtitle="Preto OLED com relevo 3D",
        is_light=False,
        is_3d=True,
        bg="#000000",
        window_border="#262626",
        surface="#0A0A0A",
        surface_alt="#121212",
        surface_hover="#1C1C1C",
        border="#222222",
        border_strong="#404040",
        bevel_top="#3D3D3D",
        divider="#181818",
        text="#F5F5F5",
        text_muted="#949494",
        text_subtle="#5E5E5E",
        accent="#F5F5F5",
        accent_hover="#FFFFFF",
        accent_pressed="#BFBFBF",
        accent_text="#000000",
        logo_top="#FFFFFF",
        logo_bottom="#B8B8B8",
        logo_mid_3d="#525252",
        logo_deep_3d="#1F1F1F",
        logo_dim="#2E2E2E",
        backdrop_rgba=(0, 0, 0, 195),
        swatches=("#000000", "#222222", "#FFFFFF"),
    ),
    ThemePalette(
        key="hoard_crimson",
        name="Hoard",
        subtitle="Paleta oficial da marca",
        is_light=False,
        is_3d=False,
        bg="#0B0B0B",
        window_border="#241A1A",
        surface="#111111",
        surface_alt="#181414",
        surface_hover="#231919",
        border="#261C1C",
        border_strong="#4A2727",
        bevel_top="#3D2222",
        divider="#1D1616",
        text="#F5F0F0",
        text_muted="#9E8B8B",
        text_subtle="#695858",
        accent="#F2625C",
        accent_hover="#F79E9A",
        accent_pressed="#9B2226",
        accent_text="#0B0B0B",
        logo_top="#F79E9A",
        logo_bottom="#F2625C",
        logo_mid_3d="#9B2226",
        logo_deep_3d="#551315",
        logo_dim="#2E1616",
        backdrop_rgba=(11, 8, 8, 188),
        swatches=("#0B0B0B", "#9B2226", "#F2625C"),
    ),
    ThemePalette(
        key="nord_slate",
        name="Nord Slate",
        subtitle="Azul-ardósia suave",
        is_light=False,
        is_3d=False,
        bg="#0D1117",
        window_border="#242C38",
        surface="#131922",
        surface_alt="#1B2330",
        surface_hover="#242F40",
        border="#232C3B",
        border_strong="#394861",
        bevel_top="#2F3B4F",
        divider="#1C2430",
        text="#E6EDF5",
        text_muted="#8B98AD",
        text_subtle="#5E6B80",
        accent="#7AA2F7",
        accent_hover="#94B5FF",
        accent_pressed="#5D87E6",
        accent_text="#0B1018",
        logo_top="#EEF4FF",
        logo_bottom="#9AB8FF",
        logo_mid_3d="#3B5284",
        logo_deep_3d="#1C2740",
        logo_dim="#253042",
        backdrop_rgba=(7, 10, 15, 184),
        swatches=("#0D1117", "#1B2330", "#7AA2F7"),
    ),
)

_THEME_MAP: dict[str, ThemePalette] = {t.key: t for t in THEMES}


def get_theme(key: str) -> ThemePalette:
    return _THEME_MAP.get(key, THEMES[0])
