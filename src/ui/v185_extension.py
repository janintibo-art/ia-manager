"""v185 : Liberté, un petit être numérique qui habite dans IA Manager."""
from src.backend.liberte import MoteurAvecLiberte
from src.ui.tabs.liberte_tab import LiberteTab

ENTREE = ("liberte_tab", "Liberté", "Un petit être numérique à élever : il parle, se souvient et choisit.")


def install_v185(window):
    if getattr(window, "_v185_liberte", False):
        return
    tab = LiberteTab()
    window.liberte_tab = tab
    window.tabs.addTab(tab, "🌱 Liberté")

    from src.ui import v149_extension as nav
    nav.GROUPS = tuple((section, tuple(entries) + ((ENTREE,) if section == "ACCUEIL" and ENTREE not in entries else ()))
                       for section, entries in nav.GROUPS)
    from src.ui import v165_extension as mode
    mode.SIMPLE_ATTRS.add("liberte_tab")
    shell = getattr(window, "studio_shell", None)
    if shell is not None and hasattr(shell, "refresh_navigation"):
        shell.refresh_navigation()
        from src.backend import settings
        mode._apply_navigation_mode(window, str(settings.get("interface_mode") or "advanced"))

    # Depuis l'application Android, il apparaît dans la liste des IA quand il est réveillé.
    serveur = window.mobile_tab.server
    serveur.engine = MoteurAvecLiberte(serveur.engine, tab.esprit_ouvert, tab.parole_mobile.emit)
    window._v185_liberte = True
