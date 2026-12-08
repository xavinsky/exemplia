"""Schéma d'un exemple décrit en YAML (bloc ```schema d'un Markdown) → SVG inline + légende.

Module partagé par l'application (`explications.py`) et le build du site (`site/build/build.py`).

Description :
  size: [largeur, hauteur]                      (viewBox, 760 x 300 par défaut)
  zones:                                        cadres pointillés
    - {label: Hors ligne, x: 10, y: 10, w: 200, h: 280}
  nodes:                                        composants, référencés par leur clé
    index: {label: Index, sub: Qdrant, focus: true, external: false,
            x: 20, y: 240, w: 150, h: 60}
  flows:                                        flux, numérotés dans l'ordre de la liste
    - {from: docs, to: index, text: "Découpage et indexation", from_side: bottom, to_side: top}

Schéma de composants (détaillé) :
  nodes: `kind` (code, gpu, disque, externe) colore le nœud, `lines` donne plusieurs sous-titres.
  zones: `id` permet d'y accrocher un flux, `bas: true` place le libellé en bas, `droite: true` à droite.
  flows: `steps: [2b, 7]` impose les numéros, ou sous-étapes, portés par la flèche ; `label` (court) s'écrit dessous ;
         `detail` alimente le tableau des liaisons, qui remplace la légende numérotée.

Les côtés de départ et d'arrivée sont déduits des positions relatives ; `from_side` / `to_side`
(left, right, top, bottom) les imposent, `offset` décale le point d'accroche le long du côté,
`via` fixe l'abscisse (ou l'ordonnée) du segment intermédiaire.
Le tracé est orthogonal, le numéro de l'étape est posé sur le segment le plus long. Le style vient
des classes CSS arch-* de la feuille de style de la page.
"""

import hashlib
import html

import yaml

NODE_W, NODE_H = 140, 56
# Largeur moyenne d'un caractère : libellé (serif gras 13 px), sous-titre (mono 10 px)
LABEL_CHAR, SUB_CHAR = 7.4, 6.1
NODE_KEYS = {"label", "sub", "lines", "kind", "x", "y", "w", "h", "focus", "external"}
KINDS = {
    "code": "code Python",
    "gpu": "calcul GPU",
    "disque": "stockage",
    "externe": "hors machine",
}
PAR_LIGNE = 3  # pastilles d'étapes par rangée


def esc(text):
    return html.escape(str(text), quote=True)


def anchor(node, side, offset=0):
    x, y, w, h = node["x"], node["y"], node.get("w", NODE_W), node.get("h", NODE_H)
    return {
        "left": (x, y + h / 2 + offset),
        "right": (x + w, y + h / 2 + offset),
        "top": (x + w / 2 + offset, y),
        "bottom": (x + w / 2 + offset, y + h),
    }[side]


def auto_sides(a, b):
    ax, ay = a["x"] + a.get("w", NODE_W) / 2, a["y"] + a.get("h", NODE_H) / 2
    bx, by = b["x"] + b.get("w", NODE_W) / 2, b["y"] + b.get("h", NODE_H) / 2
    gap_x = abs(bx - ax) - (a.get("w", NODE_W) + b.get("w", NODE_W)) / 2
    gap_y = abs(by - ay) - (a.get("h", NODE_H) + b.get("h", NODE_H)) / 2
    if gap_x >= gap_y:
        return ("right", "left") if bx > ax else ("left", "right")
    return ("bottom", "top") if by > ay else ("top", "bottom")


def route(p1, side1, p2, side2, via=None):
    """Points d'un tracé orthogonal entre deux points d'accroche."""
    (x1, y1), (x2, y2) = p1, p2
    horizontal1 = side1 in ("left", "right")
    horizontal2 = side2 in ("left", "right")
    if via is not None:
        if horizontal1:
            return [p1, (via, y1), (via, y2), p2]
        return [p1, (x1, via), (x2, via), p2]
    if horizontal1 and horizontal2:
        if abs(y1 - y2) < 0.5:
            return [p1, p2]
        mx = (x1 + x2) / 2
        return [p1, (mx, y1), (mx, y2), p2]
    if not horizontal1 and not horizontal2:
        if abs(x1 - x2) < 0.5:
            return [p1, p2]
        my = (y1 + y2) / 2
        return [p1, (x1, my), (x2, my), p2]
    if horizontal1:
        return [p1, (x2, y1), p2]
    return [p1, (x1, y2), p2]


def midpoint(points):
    """Milieu du plus long segment : là où le numéro d'étape gêne le moins."""
    best = max(
        zip(points, points[1:], strict=False),
        key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]),
    )
    (x1, y1), (x2, y2) = best
    return (x1 + x2) / 2, (y1 + y2) / 2


def check_zones(spec, nodes, source):
    """Un nœud est soit entièrement dans une zone, soit entièrement dehors : à cheval sur le
    pointillé, le schéma ne dit plus si le composant appartient au périmètre."""
    for key, node in nodes.items():
        x1, y1 = node["x"], node["y"]
        x2, y2 = x1 + node.get("w", NODE_W), y1 + node.get("h", NODE_H)
        for zone in spec.get("zones", []):
            zx1, zy1 = zone["x"], zone["y"]
            zx2, zy2 = zx1 + zone["w"], zy1 + zone["h"]
            overlaps = x1 < zx2 and x2 > zx1 and y1 < zy2 and y2 > zy1
            inside = zx1 <= x1 and x2 <= zx2 and zy1 <= y1 and y2 <= zy2
            if overlaps and not inside:
                raise ValueError(
                    f"{source}: schéma, nœud {key} à cheval sur la zone « {zone['label']} »"
                )


def check_path(points, nodes, bouts, source):
    """Un flux ne passe sous aucun autre nœud : il y disparaîtrait."""
    for (x1, y1), (x2, y2) in zip(points, points[1:], strict=False):
        for key, node in nodes.items():
            x, y = node["x"], node["y"]
            w, h = node.get("w", NODE_W), node.get("h", NODE_H)
            traverse = (
                min(x1, x2) < x + w and max(x1, x2) > x and min(y1, y2) < y + h and max(y1, y2) > y
            )
            if traverse and key not in bouts:
                raise ValueError(
                    f"{source}: schéma, le flux {bouts[0]} → {bouts[1]} traverse {key}"
                )


def _rang(etape):
    """Clé de tri d'un numéro d'étape : 2, puis 2a, 2b, puis 10."""
    texte = str(etape)
    return int(texte.rstrip("abcdefgh'")), texte


def render(spec, uid, source):
    width, height = spec.get("size", [760, 300])
    nodes = spec.get("nodes", {})
    marker = f"{uid}-arrow"
    out = [
        f'<svg class="arch" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="Schéma d\'ensemble">',
        f'<defs><marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse"><path class="arch-arrow" d="M0,0 L10,5 L0,10 z"/>'
        f"</marker></defs>",
    ]
    for zone in spec.get("zones", []):
        label_y = zone["y"] + (zone["h"] - 8 if zone.get("bas") else 16)
        x, ancre = zone["x"] + 10, "start"
        if zone.get("droite"):
            x, ancre = zone["x"] + zone["w"] - 10, "end"
        out.append(
            f'<rect class="arch-zone" x="{zone["x"]}" y="{zone["y"]}" width="{zone["w"]}" height="{zone["h"]}"/>'
            f'<text class="arch-zone-label" x="{x}" y="{label_y}" text-anchor="{ancre}">{esc(zone["label"])}</text>'
        )
    check_zones(spec, nodes, source)
    flows_svg, steps_svg, legend, liaisons = [], [], [], []
    ends = {z["id"]: z for z in spec.get("zones", []) if "id" in z} | nodes
    for i, flow in enumerate(spec.get("flows", []), start=1):
        try:
            a, b = ends[flow["from"]], ends[flow["to"]]
        except KeyError as err:
            raise ValueError(f"{source}: schéma, nœud inconnu {err}") from None
        s1, s2 = auto_sides(a, b)
        s1, s2 = flow.get("from_side", s1), flow.get("to_side", s2)
        p1 = anchor(a, s1, flow.get("from_offset", flow.get("offset", 0)))
        p2 = anchor(b, s2, flow.get("to_offset", flow.get("offset", 0)))
        points = route(p1, s1, p2, s2, flow.get("via"))
        check_path(points, nodes, (flow["from"], flow["to"]), source)
        d = "M" + " L".join(f"{x:g},{y:g}" for x, y in points)
        dash = " arch-flow-control" if flow.get("control") else ""
        flows_svg.append(f'<path class="arch-flow{dash}" d="{d}" marker-end="url(#{marker})"/>')
        mx, my = midpoint(points)
        numeros = flow.get("steps", [i])
        rangees = [numeros[k : k + PAR_LIGNE] for k in range(0, len(numeros), PAR_LIGNE)]
        for r, rangee in enumerate(rangees):
            cy = my + (r - (len(rangees) - 1) / 2) * 20
            for c, numero in enumerate(rangee):
                cx = mx + (c - (len(rangee) - 1) / 2) * 21
                serre = ' style="font-size:9px"' if len(str(numero)) > 2 else ""
                steps_svg.append(
                    f'<circle class="arch-step" cx="{cx:g}" cy="{cy:g}" r="10"/>'
                    f'<text class="arch-step-text" x="{cx:g}" y="{cy + 4:g}"{serre}>{numero}</text>'
                )
        if "label" in flow:
            ly = my + len(rangees) * 10 + 12
            steps_svg.append(
                f'<text class="arch-flow-label" x="{mx:g}" y="{ly:g}">{esc(flow["label"])}</text>'
            )
        if "detail" in flow:
            titres = [ends[flow[bout]]["label"] for bout in ("from", "to")]
            liaisons.append((numeros, " → ".join(titres), flow["detail"]))
        elif "text" in flow:
            legend.append(flow["text"])
    for key, node in nodes.items():
        unknown = set(node) - NODE_KEYS
        if unknown:
            # typiquement une valeur non guillemetée contenant une virgule dans un mapping YAML {…}
            raise ValueError(f"{source}: schéma, nœud {key}, clés inconnues {sorted(unknown)}")
        x, y = node["x"], node["y"]
        w, h = node.get("w", NODE_W), node.get("h", NODE_H)
        cls = "arch-node"
        for drapeau in ("focus", "external"):
            if node.get(drapeau):
                cls += f" {drapeau}"
        if "kind" in node:
            cls += f" kind-{node['kind']}"
        out_node = [f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}"/>']
        lignes = node.get("lines") or ([node["sub"]] if node.get("sub") else [])
        needed = 20 + max(len(node["label"]) * LABEL_CHAR, *(len(s) * SUB_CHAR for s in lignes), 0)
        if needed > w:
            raise ValueError(
                f"{source}: schéma, nœud {key} trop étroit pour son texte (w={w}, il faut ~{needed:.0f})"
            )
        tx = x + 12
        label_y = y + h / 2 + 5 - 7.5 * len(lignes)
        out_node.append(
            f'<text class="arch-label" x="{tx}" y="{label_y:g}">{esc(node["label"])}</text>'
        )
        for k, ligne in enumerate(lignes, start=1):
            out_node.append(
                f'<text class="arch-sub" x="{tx}" y="{label_y + 15 * k:g}">{esc(ligne)}</text>'
            )
        out.append("".join(out_node))
    out[len(spec.get("zones", [])) + 2 : len(spec.get("zones", [])) + 2] = flows_svg
    out.extend(steps_svg)
    out.append("</svg>")
    suite = ""
    if legend:
        suite += (
            '<ol class="arch-legend">' + "".join(f"<li>{esc(s)}</li>" for s in legend) + "</ol>"
        )
    kinds = [k for k in KINDS if any(n.get("kind") == k for n in nodes.values())]
    if kinds:
        suite += (
            '<p class="arch-kinds">'
            + "".join(f'<span class="kind-{k}">{KINDS[k]}</span>' for k in kinds)
            + "</p>"
        )
    if liaisons:
        lignes = "".join(
            "<tr><td>"
            + "".join(f'<b class="arch-num">{n}</b>' for n in numeros)
            + f"</td><td>{esc(trajet)}</td><td>{esc(detail)}</td></tr>"
            for numeros, trajet, detail in sorted(
                liaisons, key=lambda item: [_rang(n) for n in item[0]]
            )
        )
        suite += (
            '<table class="arch-liaisons"><thead><tr><th>Étapes</th><th>Liaison</th>'
            f"<th>Échange</th></tr></thead><tbody>{lignes}</tbody></table>"
        )
    return '<figure class="block-diagram arch-figure">' + "".join(out) + suite + "</figure>\n"


def installer(md):
    """Fait dessiner les blocs ```schema par un analyseur markdown-it."""
    rendu_bloc = md.renderer.rules["fence"]

    def fence(tokens, idx, options, env):
        token = tokens[idx]
        if token.info.strip() != "schema":
            return rendu_bloc(tokens, idx, options, env)
        uid = "schema-" + hashlib.sha1(token.content.encode()).hexdigest()[:8]
        return render(yaml.safe_load(token.content), uid, uid)

    md.renderer.rules["fence"] = fence
    return md
