"""Petit ordonnanceur pour les microprogrammes du VU1 (PS2).

On écrit les opérations dans l'ordre logique, sans se soucier des délais ; `Bloc.ordonner()` les range par paires
(haut, bas) en respectant les dépendances et les durées du processeur vectoriel :
  - résultat d'une opération flottante ou d'une lecture mémoire : 4 cycles (le VU attend tout seul, on évite seulement l'attente) ;
  - DIV : 7 cycles avant de lire Q, et CLIP : 4 cycles avant FCAND : le VU n'attend PAS, ces écarts sont obligatoires.
"""
import re

HAUT = re.compile(r'^(ADD|SUB|MUL|MADD|MSUB|MAX|MINI|OPMULA|OPMSUB|ITOF|FTOI|CLIP|ABS)')
CHAMPS = 'xyzw'


def _reg(t):
    m = re.fullmatch(r'(VF\d\d)([xyzw]*)', t)
    return (m.group(1), m.group(2)) if m else None


class Op:
    def __init__(self, texte):
        self.t = texte
        nom, _, reste = texte.partition(' ')
        base, _, masque = nom.partition('.')
        args = [a.strip() for a in reste.split(',')] if reste else []
        self.base, self.haut = base, bool(HAUT.match(base))
        self.lit, self.ecrit = set(), set()
        self.lat = 1
        champs = masque or CHAMPS

        def lire(a, ch):
            r = _reg(a)
            if r:
                if r[0] != 'VF00':
                    self.lit |= {(r[0], c) for c in (r[1] or ch)}
            elif a.startswith('VI'):
                if a != 'VI00':
                    self.lit.add((a, ''))
            elif a in ('Q', 'ACC', 'I'):
                self.lit |= {(a, c) for c in ch} if a == 'ACC' else {(a, '')}

        def ecrire(a, ch):
            r = _reg(a)
            if r:
                self.ecrit |= {(r[0], c) for c in ch}
            elif a.startswith('VI'):
                self.ecrit.add((a, ''))
            elif a in ('ACC',):
                self.ecrit |= {(a, c) for c in ch}

        if self.haut:
            if base.startswith('CLIP'):
                for a in args:
                    lire(a, 'xyz')
                self.ecrit.add(('CLIP', ''))
                self.lat = 4
            else:
                ecrire(args[0], champs)
                self.lat = 1 if args[0] == 'ACC' else 4
                for a in args[1:]:
                    lire(a, champs)
                if base.endswith('q'):
                    self.lit.add(('Q', ''))
                if base.startswith('MADD') or base.startswith('MSUB'):
                    self.lit |= {('ACC', c) for c in champs}
        elif base in ('LQ', 'ILW'):
            ecrire(args[0], champs)
            self.lit.add((re.search(r'\((VI\d\d)\)', args[1]).group(1), ''))
            self.lat = 4
        elif base in ('SQ', 'ISW'):
            lire(args[0], champs)
            self.lit.add((re.search(r'\((VI\d\d)\)', args[1]).group(1), ''))
            self.ecrit.add(('MEM', self.t))
        elif base == 'DIV':
            self.ecrit.add(('Q', ''))
            for a in args[1:]:
                lire(a, '')
            self.lat = 8
        elif base == 'FCAND':
            self.ecrit.add(('VI01', ''))
            self.lit.add(('CLIP', ''))
        elif base in ('MTIR', 'MFIR', 'MOVE', 'MR32'):
            ecrire(args[0], champs)
            lire(args[1], '' if base == 'MTIR' else champs)
            self.lat = 1 if base == 'MTIR' else 4
        elif base.startswith('I'):   # IADD, IADDIU, IAND, IOR, ISUB...
            ecrire(args[0], '')
            for a in args[1:]:
                lire(a, '')
        else:
            raise ValueError(texte)
        self.lit = {r for r in self.lit if r[0] != 'VF00'}


class Bloc:
    def __init__(self):
        self.ops = []

    def __call__(self, texte):
        self.ops.append(Op(texte))

    def ordonner(self):
        ops, n = self.ops, len(self.ops)
        succ = [[] for _ in range(n)]
        npred = [0] * n
        for j in range(n):
            for i in range(j):
                a, b, d = ops[i], ops[j], None
                if a.ecrit & b.lit:
                    d = a.lat
                if a.ecrit & b.ecrit:
                    d = max(d or 0, 1)
                if a.lit & b.ecrit:            # le lecteur doit partir avant (ou en même temps)
                    d = max(d or 0, 0)
                if d is not None:
                    succ[i].append((j, d))
                    npred[j] += 1
        prio = [0] * n
        for i in range(n - 1, -1, -1):
            prio[i] = max([prio[j] + d for j, d in succ[i]] + [ops[i].lat])
        tot = [0] * n
        fait, cycle, lignes = 0, 0, []
        libres = {i for i in range(n) if not npred[i]}
        while fait < n:
            paire = [None, None]
            pris = set()
            for cote in (0, 1):
                c = [i for i in libres if tot[i] <= cycle and ops[i].haut == (cote == 0)]
                # un résultat écrit par les deux moitiés d'une paire dans le même registre est interdit
                if cote and paire[0] is not None:
                    v = {r for r, _ in ops[paire[0]].ecrit}
                    c = [i for i in c if not v & {r for r, _ in ops[i].ecrit}]
                if c:
                    i = max(c, key=lambda k: (prio[k], -k))
                    paire[cote] = i
                    pris.add(i)
                    libres.discard(i)
                    for j, d in succ[i]:
                        tot[j] = max(tot[j], cycle + d)
                        npred[j] -= 1
                        # une écriture « après lecture » ne peut partager le cycle que si elle est dans l'autre moitié
                        if not npred[j]:
                            libres.add(j)
                    fait += 1
            lignes.append(tuple(ops[i].t if i is not None else 'NOP' for i in paire))
            cycle += 1
        return lignes
