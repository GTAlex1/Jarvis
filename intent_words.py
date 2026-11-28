"""Exact Spanish action forms shared by normalization and semantic boundaries."""
import re

# Group exact verb surfaces by intent. Clitics are stripped only when the
# resulting form belongs to a known verb.
VERBS = {
    "abre": ("abre", "abrir", "abrire", "abrase", "arranca", "arrancar", "iniciar", "inicia", "ejecuta", "ejecutar"),
    "cierra": ("cierra", "cerra", "cerrar", "cerrare", "cierre", "cierres", "quita", "quitar", "quite", "quites"),
    "minimiza": ("minimiza", "minimizar", "minimizare", "minimice"),
    "maximiza": ("maximiza", "maximizar", "maximizare", "maximice"),
    "restaura": ("restaura", "restaurar", "restaurare", "restaure"),
    "enfoca": ("enfoca", "enfocar", "enfocare", "enfoque", "activar", "activa"),
    "centra": ("centra", "centrar", "centrare", "centre"),
    "mueve": ("mueve", "mover", "movere", "mueva", "colocar", "coloca"),
    "pon": ("pon", "poner", "pone"),
    "reinicia": ("reinicia", "reiniciar", "reinicie", "reiniciare"),
    "apaga": ("apaga", "apagar", "apague", "apagare"),
}
VARIANTS = {form: verb for verb, forms in VERBS.items() for form in forms}
CLITIC = re.compile(r"(?:melo|mela|melos|melas|me|nos|los|las|lo|la)$")


def colloquial_verb(word):
    root = CLITIC.sub("", word)
    return (VARIANTS.get(word) or VARIANTS.get(root)
            or VARIANTS.get(CLITIC.sub("", word.removesuffix("s"))) or word)
