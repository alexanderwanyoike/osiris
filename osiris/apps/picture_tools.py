"""The picture tools, among the Harness's own: painting needs the person's
image model and FAL key, which are the Harness's. They act on Osiris's Themes
through osiris.themes.actions, and check the Theme before anything is painted,
so a label in use or a missing Theme costs the person nothing."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from osiris.apps.session_tools import Logged, explained_by
from osiris.harness.media.error import MediaError
from osiris.harness.media.pictures import Pictures
from osiris.themes import actions
from osiris.themes.store import ThemeStore

TOLD = """\
When the person describes a picture for their desktop, make_picture_theme
generates it and makes the theme from it. Each picture costs the person money,
so make one unless they ask for more; if it says FAL is not connected, tell
them where to add a key. It uses their default image model. When they name
another, get its exact id from find_image_models and pass it as image_model;
never pick a different model yourself, because prices differ. If they want to
keep using a model, set_default_image_model saves it."""

#: Added to a half's description, so a pair's pictures suit their Themes.
LIGHT_PICTURE = "A light picture, bright enough to sit behind a light desktop"
DARK_PICTURE = "A dark picture, deep enough to sit behind a dark desktop"
#: Added to each description, so the picture works behind a desktop.
PICTURE_STYLE = "wide desktop wallpaper, no text"

LOOK = ToolAnnotations(read_only_hint=True)
UNDOABLE = ToolAnnotations(read_only_hint=False, destructive_hint=False)


def explained[**P, R](tool: Callable[P, R]) -> Callable[P, R]:
    return explained_by((actions.ThemeActionError, MediaError), tool)


def add_picture_tools(
    tools: MCPServer, store: ThemeStore, pictures: Pictures, logged: Logged
) -> None:
    @tools.tool(annotations=LOOK)
    @explained
    def find_image_models(search: str = "") -> dict[str, object]:
        """FAL's image models and the person's default one. The search matches
        model names better than styles; leave it empty to see a selection.
        """
        return {
            "default": pictures.default_image_model(),
            "models": [asdict(model) for model in pictures.find(search)],
        }

    @tools.tool(annotations=UNDOABLE)
    @explained
    def set_default_image_model(model: str = "") -> str:
        """Make a model the person's default for pictures, when they ask to keep
        using it.

        model: its exact id from find_image_models; empty goes back to the
            default Osiris ships.
        """
        previous = pictures.saved_choice()
        pictures.choose(model)
        model = model or pictures.default_image_model()
        logged.write(
            "changed",
            summary=f"Made {model} the default image model",
            undo={"action": "set_default_image_model", "model": previous},
        )
        return f"{model} now makes the person's pictures unless they name another."

    @tools.tool(annotations=UNDOABLE)
    @explained
    def paint_theme_wallpaper(name: str, picture: str, image_model: str = "") -> str:
        """Paint a wallpaper for a theme with the person's image model and give
        it to the theme: a light picture for a light theme, a dark one for a
        dark theme. Each call can cost the person money.

        name: the theme's name from list_themes.
        picture: what the picture shows, in a sentence or two.
        image_model: a model's exact id from find_image_models, only when the
            person asked for that model; leave it out to use their default.
        """
        theme = actions.find(store, name)
        used = image_model or pictures.default_image_model()
        tone = DARK_PICTURE if theme["dark"] else LIGHT_PICTURE
        data = pictures.make(f"{picture}. {tone}. {PICTURE_STYLE}", used)
        previous = actions.wear_painting(store, name, data, pictures.keep)
        logged.write(
            "changed",
            summary=f"Painted a wallpaper for {theme['label']} with {used}",
            undo={"action": "set_wallpaper", "name": name, "wallpaper": previous or ""},
        )
        return f"Painted a wallpaper for {theme['label']} with {used}."

    @tools.tool(annotations=UNDOABLE)
    @explained
    def make_picture_theme(label: str, picture: str, image_model: str = "") -> str:
        """Generate a picture, make a theme from it and apply it to the desktop.
        The picture is the wallpaper and Osiris takes the colours from it. Each
        call can cost the person money, so make one unless they ask for more.

        label: what the person will see it called, such as "Misty Forest".
        picture: what the picture shows, in a sentence or two.
        image_model: a model's exact id from find_image_models, only when the
            person asked for that model; leave it out to use their default.
        """
        actions.unused_name(store, label)
        used = image_model or pictures.default_image_model()
        data = pictures.make(f"{picture}. {PICTURE_STYLE}", used)
        name = actions.create_picture_theme(
            store, label=label, picture=data, keep=pictures.keep
        )
        logged.write(
            "changed",
            summary=f"Made {label} with {used}",
            undo={"action": "delete_theme", "name": name},
        )
        previous = actions.apply_theme(store, name)
        logged.write(
            "changed",
            summary=f"Applied {label}",
            undo={"action": "apply_theme", "name": previous} if previous else None,
        )
        kept = actions.find(store, name)["wallpaper"]
        return f"Made {label} with {used} from a new picture at {kept} and applied it."
