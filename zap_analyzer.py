"""
WhatsApp Chat Analyzer
Suporta arquivos .txt e .csv exportados do WhatsApp
Gera dashboard em PDF com graficos apos a analise.

Dependencias:
    pip install matplotlib reportlab
"""

import re
import sys
import csv
import os
import io
from collections import defaultdict, Counter
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, HRFlowable, PageBreak,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT


# ──────────────────────────────────────────────
# PALETA
# ──────────────────────────────────────────────
GREEN      = '#25D366'
DARK_GREEN = '#128C7E'
TEAL       = '#075E54'
LIGHT_GREEN= '#DCF8C6'
GRAY_BG    = '#F0F2F5'
DARK_TEXT  = '#111B21'
MID_TEXT   = '#667781'
ORANGE     = '#FF6B35'
BLUE       = '#4A90D9'

CHART_COLORS = ['#25D366','#128C7E','#4A90D9','#FF6B35',
                '#9B59B6','#E74C3C','#F39C12','#1ABC9C',
                '#3498DB','#E67E22']


# ──────────────────────────────────────────────
# PARSING
# ──────────────────────────────────────────────
PATTERNS = [
    re.compile(r'^(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2})(?::\d{2})?\s*[-\u2013]\s+([^:]+?):\s+(.+)$'),
    re.compile(r'^\[(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?)\]\s+([^:]+?):\s+(.+)$'),
]
SYSTEM_KW = [
    'mensagens e chamadas','cifradas','mudou','adicionou','saiu','criou','removeu',
    'messages and calls','end-to-end','changed','added','left','created','removed',
    '<midia oculta>','<media omitted>',
]


def parse_txt(path):
    msgs, cur = [], None
    with open(path, encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.rstrip('\n')
            matched = False
            for pat in PATTERNS:
                m = pat.match(line)
                if m:
                    if cur: msgs.append(cur)
                    ds, ts, author, text = m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()
                    dt = None
                    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%y %H:%M"):
                        try: dt = datetime.strptime(f"{ds} {ts}", fmt); break
                        except ValueError: pass
                    cur = {"datetime": dt, "author": author, "text": text}
                    matched = True; break
            if not matched and cur:
                cur["text"] += " " + line.strip()
    if cur: msgs.append(cur)
    return [m for m in msgs if not any(k in m["text"].lower() for k in SYSTEM_KW)]


def parse_csv(path):
    msgs = []
    with open(path, encoding='utf-8', errors='ignore', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            text   = row.get('message') or row.get('mensagem') or row.get('text') or ''
            author = row.get('sender') or row.get('autor') or row.get('author') or row.get('from') or 'Desconhecido'
            dr     = row.get('date') or row.get('data') or row.get('timestamp') or ''
            dt = None
            for fmt in ("%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M:%S", "%d/%m/%y %H:%M"):
                try: dt = datetime.strptime(dr.strip(), fmt); break
                except ValueError: pass
            if text.strip():
                msgs.append({"datetime": dt, "author": author.strip(), "text": text.strip()})
    return msgs


def load_file(path):
    return parse_csv(path) if path.lower().endswith('.csv') else parse_txt(path)


# ──────────────────────────────────────────────
# FILTRO MORFOLÓGICO: só substantivos e verbos
# ──────────────────────────────────────────────

# Palavras funcionais a excluir (artigos, preposições, pronomes,
# conjunções, advérbios, interjeições, contrações, gírias neutras)
_EXCLUDED = {
    # artigos
    'o','a','os','as','um','uma','uns','umas',
    # preposições e contrações
    'de','do','da','dos','das','em','no','na','nos','nas','ao','aos','a',
    'pelo','pela','pelos','pelas','por','para','com','sem','sob','sobre',
    'ate','apos','ante','entre','desde','durante','mediante','perante',
    'pro','pra','pros','pras',
    # pronomes pessoais/oblíquos/possessivos/demonstrativos/indefinidos
    'eu','tu','ele','ela','nos','vos','eles','elas','voce','voces',
    'me','te','se','lhe','lhes','mim','ti','si','nos','vos',
    'meu','minha','meus','minhas','teu','tua','teus','tuas',
    'seu','sua','seus','suas','nosso','nossa','nossos','nossas',
    'esse','essa','esses','essas','este','esta','estes','estas',
    'aquele','aquela','aqueles','aquelas','isso','isto','aquilo',
    'que','quem','qual','quais','quanto','quantos','quanta','quantas',
    'alguem','ninguem','algo','nada','tudo','todo','toda','todos','todas',
    'outro','outra','outros','outras','mesmo','mesma','mesmos','mesmas',
    'cada','qualquer','quaisquer','certo','certa',
    # conjunções
    'e','ou','mas','porem','contudo','todavia','entretanto','logo',
    'portanto','porque','pois','se','quando','embora','caso','como',
    'assim','que','nem','ora','seja','quer',
    # advérbios comuns e interjeições
    'nao','sim','ja','so','ainda','tambem','sempre','nunca','jamais',
    'muito','pouco','mais','menos','bem','mal','aqui','la','ali',
    'agora','antes','depois','logo','cedo','tarde','hoje','ontem',
    'amanha','talvez','quase','apenas','ate','so','demais','bastante',
    'ai','aí','ne','ta','ok','ah','oh','oi','ola','opa','uau','ei',
    'hm','hein','oxe','vish','nossa','caramba','puxa',
    # verbos auxiliares / cópula / alta frequência funcional
    'ser','estar','ter','haver','ir','vir','poder','dever','querer',
    'saber','precisar','ficar','fazer','dar','ver','falar','dizer','colocar',
    'tirar','trazer','levar','deixar','chegar','sair','entrar','voltar',
    'foi','era','sao','estao','tem','tinha','tinha','tive','fui',
    'estou','esta','estava','fica','ficou','faz','fez','vai','vao',
    'quer','pode','deve','sabe','disse','falou','falei','disse',
    'tava','tou','tah','tah','num','numa','nuns','numas',
    # gírias/abreviações neutras
    'kk','kkk','kkkk','rs','rsrs','haha','hehe','lol','omg','wtf',
    'tbm','tb','blz','vlw','flw','abs','obg','msm','vdd','nss',
    'cmg','vc','vcs','qdo','pq','oq','dq','nq','sq',
    # inglês frequente em chats
    'the','and','to','of','in','is','it','you','that','he','was',
    'for','on','are','with','as','at','be','from','this','not',
    'have','by','we','or','an','but','they','his','her','she',
}

# Sufixos derivacionais de substantivos em português
_NOUN_SUFFIXES = (
    'acao','icao','cao','sao','dade','idade','eza','ura','ismo',
    'ista','eiro','eira','mento','ncia','encia','anca',
    'agem','ivo','iva','oso','osa','inha','inho',
    'ada','ido','ida','ico','ica','ulo','ula','culo',
    'orio','oria','ante','ente','ao',
    'ade','ude','ume','ema','oma','ama',
    'eta','ota','ita','elo','ela','ario','aria',
    'elho','alho','olho','ulho','undo','unda',
)

# Sufixos de formas verbais conjugadas (sem infinitivos curtos para evitar falso positivo)
_VERB_SUFFIXES = (
    'ando','endo','indo',           # gerúndios
    'ado','ido',                    # particípios regulares
    'ei','ou','eu','iu',            # pretérito perfeito 1ª/3ª pessoa
    'ava','ia',                     # pretérito imperfeito
    'arei','erei','irei',           # futuro do presente
    'aria','eria','iria',           # futuro do pretérito
    'amos','emos','imos',           # 1ª pessoa plural
    'aram','eram','iram',           # pretérito 3ª plural
    'asse','esse','isse',           # subjuntivo imperfeito
)

import unicodedata as _ud

def _normalize(word: str) -> str:
    """Remove acentos via NFD para comparar com sufixos ASCII."""
    return ''.join(
        c for c in _ud.normalize('NFD', word.lower())
        if _ud.category(c) != 'Mn'
    )

# Substantivos e verbos comuns cujas raízes não têm sufixo detectável
_COMMON_NOUNS_VERBS = {
    # cotidiano / relacionamentos
    'casa','dia','hora','vez','tempo','lugar','parte','vida','coisa','gente',
    'noite','manha','tarde','ano','mes','semana','mundo','pessoa','homem',
    'mulher','filho','filha','pai','mae','amigo','amiga','amor','saudade',
    'alegria','tristeza','medo','carinho','amizade',
    # comida e lazer
    'festa','jogo','carro','rua','bairro','cidade','pais','cafe','agua',
    'pizza','bolo','cerveja','vinho','almoco','jantar','comida','bebida',
    'musica','filme','serie','canal','treino','academia','parque','praia',
    # trabalho / tecnologia
    'trabalho','empresa','projeto','cliente','produto','servico','contrato',
    'reuniao','equipe','colega','chefe','cargo','salario','vaga',
    'foto','video','link','chat','post','email','site','celular','computador',
    'internet','aplicativo','arquivo','sistema','banco','mercado',
    # saúde / educação
    'medico','hospital','remedio','saude','consulta',
    'escola','faculdade','curso','aula','prova','nota','livro',
    # viagem
    'viagem','hotel','voo','passagem','passeio','encontro',
    'aniversario','casamento','dinheiro',
    # esportes e lazer
    'futebol','basquete','volei','tenis','natacao','corrida','ciclismo',
    'gol','time','treino','campeonato','torneio','partida',
    # verbos irregulares de raiz curta
    'veio','vejo','ouvi','soube','quis','fez','pos',
}


def is_noun_or_verb(word: str) -> bool:
    """
    Heurística morfológica: aceita a palavra se ela tiver
    sufixo típico de substantivo OU de verbo em português,
    ou se estiver na lista de substantivos/verbos comuns.
    Rejeita palavras funcionais da lista _EXCLUDED.
    Mínimo de 4 caracteres para evitar ruído.
    """
    if len(word) < 4:
        return False
    norm = _normalize(word)
    if norm in _EXCLUDED:
        return False
    if norm in _COMMON_NOUNS_VERBS:
        return True
    if any(norm.endswith(s) for s in _NOUN_SUFFIXES):
        return True
    if any(norm.endswith(s) for s in _VERB_SUFFIXES):
        return True
    return False


# ──────────────────────────────────────────────
# ANALISE
# ──────────────────────────────────────────────

def is_media(t):
    return any(k in t.lower() for k in ['<midia oculta>','<media omitted>',
        'image omitted','video omitted','audio omitted','sticker omitted'])

def analyze(messages):
    stats = {
        "total_messages": len(messages),
        "per_author": defaultdict(lambda: {"messages":0,"words":0,"media":0,"chars":0}),
        "by_hour": Counter(), "by_weekday": Counter(), "by_month": Counter(),
        "top_words": Counter(),
        "longest_message": {"author":"","text":"","length":0},
        "first_message": None, "last_message": None,
        "total_words": 0, "total_media": 0,
    }
    dts = [m for m in messages if m["datetime"]]
    if dts:
        stats["first_message"] = min(dts, key=lambda x: x["datetime"])
        stats["last_message"]  = max(dts, key=lambda x: x["datetime"])

    WD = ['Segunda','Terca','Quarta','Quinta','Sexta','Sabado','Domingo']
    for msg in messages:
        author, text, dt = msg["author"], msg["text"], msg["datetime"]
        a = stats["per_author"][author]
        a["messages"] += 1; a["chars"] += len(text)
        if is_media(text):
            a["media"] += 1; stats["total_media"] += 1
        else:
            wc = len(text.split()); a["words"] += wc; stats["total_words"] += wc
            words = re.findall(r'\b[a-zA-Z\u00c0-\u024f]{4,}\b', text.lower())
            # Mantém apenas substantivos e verbos via heurística morfológica
            stats["top_words"].update(w for w in words if is_noun_or_verb(w))
            if len(text) > stats["longest_message"]["length"]:
                stats["longest_message"] = {"author":author,"text":text,"length":len(text)}
        if dt:
            stats["by_hour"][dt.hour] += 1
            stats["by_weekday"][WD[dt.weekday()]] += 1
            stats["by_month"][dt.strftime("%b/%Y")] += 1
    return stats


# ──────────────────────────────────────────────
# TERMINAL
# ──────────────────────────────────────────────
def bar(v, mx, w=30):
    f = int((v/mx)*w) if mx else 0
    return '#'*f + '.'*(w-f)

def print_report(stats):
    sep = '-'*55
    print(f"\n{'WhatsApp Chat Analyzer':^55}")
    print('='*55)
    if stats["first_message"] and stats["last_message"]:
        f = stats["first_message"]["datetime"].strftime("%d/%m/%Y")
        l = stats["last_message"]["datetime"].strftime("%d/%m/%Y")
        d = (stats["last_message"]["datetime"] - stats["first_message"]["datetime"]).days
        print(f"  Periodo : {f} -> {l}  ({d} dias)")
    print(sep)
    print(f"  Mensagens  : {stats['total_messages']:,}")
    print(f"  Palavras   : {stats['total_words']:,}")
    print(f"  Midias     : {stats['total_media']:,}")
    print(sep)
    for author, d in sorted(stats["per_author"].items(), key=lambda x: -x[1]["messages"]):
        pct = d["messages"]/stats["total_messages"]*100 if stats["total_messages"] else 0
        print(f"  {author[:22]:<22} {d['messages']:>5,} msgs  {pct:.1f}%")
    print(f"\n{'Analise concluida!':^55}\n")


# ──────────────────────────────────────────────
# GRAFICOS
# ──────────────────────────────────────────────
def fig_to_img(fig, dpi=150):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=dpi, bbox_inches='tight', facecolor=fig.get_facecolor())
    buf.seek(0); plt.close(fig)
    return buf


def chart_bar_authors(stats):
    data = sorted(stats["per_author"].items(), key=lambda x: -x[1]["messages"])[:10]
    names  = [d[0][:20] for d in data][::-1]
    values = [d[1]["messages"] for d in data][::-1]
    fig, ax = plt.subplots(figsize=(8, max(3, len(names)*0.55)))
    fig.patch.set_facecolor(GRAY_BG); ax.set_facecolor(GRAY_BG)
    bars = ax.barh(names, values, color=CHART_COLORS[:len(names)], height=0.6, edgecolor='white')
    mx = max(values) if values else 1
    for b, v in zip(bars, values):
        ax.text(v+mx*0.01, b.get_y()+b.get_height()/2, f'{v:,}',
                va='center', ha='left', fontsize=9, color=DARK_TEXT, fontweight='bold')
    ax.set_xlim(0, mx*1.18)
    ax.spines[['top','right','bottom']].set_visible(False)
    ax.spines['left'].set_color('#DDD')
    ax.tick_params(colors=DARK_TEXT, labelsize=9)
    ax.grid(axis='x', color='white', linewidth=1)
    ax.set_title('Mensagens por Participante', fontsize=13, fontweight='bold', color=DARK_TEXT, pad=10)
    fig.tight_layout(); return fig_to_img(fig)


def chart_pie_authors(stats):
    data = sorted(stats["per_author"].items(), key=lambda x: -x[1]["messages"])[:8]
    names = [d[0][:18] for d in data]; values = [d[1]["messages"] for d in data]
    fig, ax = plt.subplots(figsize=(6, 5))
    fig.patch.set_facecolor(GRAY_BG)
    wedges, _, autos = ax.pie(values, autopct='%1.1f%%', colors=CHART_COLORS[:len(names)],
        startangle=140, pctdistance=0.75, wedgeprops={'edgecolor':'white','linewidth':2})
    for at in autos: at.set_fontsize(8); at.set_color('white'); at.set_fontweight('bold')
    ax.legend(wedges, names, loc='lower center', bbox_to_anchor=(0.5,-0.18), ncol=2, fontsize=8, frameon=False)
    ax.set_title('Distribuicao de Mensagens', fontsize=12, fontweight='bold', color=DARK_TEXT, pad=10)
    fig.tight_layout(); return fig_to_img(fig)


def chart_by_hour(stats):
    hours = list(range(24)); values = [stats["by_hour"].get(h, 0) for h in hours]
    fig, ax = plt.subplots(figsize=(9, 3.5))
    fig.patch.set_facecolor(GRAY_BG); ax.set_facecolor(GRAY_BG)
    ax.fill_between(hours, values, alpha=0.3, color=GREEN)
    ax.plot(hours, values, color=DARK_GREEN, linewidth=2.5, marker='o',
            markersize=5, markerfacecolor='white', markeredgecolor=DARK_GREEN, markeredgewidth=1.5)
    if values:
        ph = max(range(24), key=lambda h: stats["by_hour"].get(h, 0))
        ax.axvline(ph, color=ORANGE, linewidth=1.5, linestyle='--', alpha=0.7)
        ax.text(ph+0.3, max(values)*0.9, f'Pico: {ph:02d}h', color=ORANGE, fontsize=9, fontweight='bold')
    ax.set_xticks(hours); ax.set_xticklabels([f'{h:02d}h' for h in hours], fontsize=7, color=MID_TEXT)
    ax.tick_params(axis='y', colors=MID_TEXT, labelsize=8)
    ax.spines[['top','right']].set_visible(False); ax.spines[['left','bottom']].set_color('#DDD')
    ax.grid(axis='y', color='white', linewidth=1)
    ax.set_title('Atividade por Hora do Dia', fontsize=13, fontweight='bold', color=DARK_TEXT, pad=10)
    ax.set_ylabel('Mensagens', color=MID_TEXT, fontsize=9)
    fig.tight_layout(); return fig_to_img(fig)


def chart_by_weekday(stats):
    order = ['Segunda','Terca','Quarta','Quinta','Sexta','Sabado','Domingo']
    labels = ['Seg','Ter','Qua','Qui','Sex','Sab','Dom']
    values = [stats["by_weekday"].get(d, 0) for d in order]
    mx = max(values) if values else 1
    clrs = [GREEN if v == mx else BLUE for v in values]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    fig.patch.set_facecolor(GRAY_BG); ax.set_facecolor(GRAY_BG)
    bars = ax.bar(labels, values, color=clrs, width=0.6, edgecolor='white')
    for b, v in zip(bars, values):
        ax.text(b.get_x()+b.get_width()/2, b.get_height()+mx*0.01, f'{v:,}',
                ha='center', va='bottom', fontsize=8, color=DARK_TEXT, fontweight='bold')
    ax.spines[['top','right','left']].set_visible(False); ax.spines['bottom'].set_color('#DDD')
    ax.tick_params(colors=MID_TEXT, labelsize=9); ax.set_yticks([])
    ax.set_title('Mensagens por Dia da Semana', fontsize=12, fontweight='bold', color=DARK_TEXT, pad=10)
    fig.tight_layout(); return fig_to_img(fig)


def chart_top_words(stats):
    top = stats["top_words"].most_common(15)
    if not top: return None
    words = [w[0] for w in top][::-1]; counts = [w[1] for w in top][::-1]
    fig, ax = plt.subplots(figsize=(7, 5))
    fig.patch.set_facecolor(GRAY_BG); ax.set_facecolor(GRAY_BG)
    bars = ax.barh(words, counts, color=[CHART_COLORS[i%len(CHART_COLORS)] for i in range(len(words))],
                   height=0.65, edgecolor='white')
    mx = max(counts) if counts else 1
    for b, v in zip(bars, counts):
        ax.text(v+mx*0.01, b.get_y()+b.get_height()/2, f'{v:,}',
                va='center', ha='left', fontsize=8.5, color=DARK_TEXT, fontweight='bold')
    ax.set_xlim(0, mx*1.18)
    ax.spines[['top','right','bottom']].set_visible(False); ax.spines['left'].set_color('#DDD')
    ax.tick_params(colors=DARK_TEXT, labelsize=9); ax.grid(axis='x', color='white', linewidth=1)
    ax.set_title('Top 15 Palavras Mais Usadas', fontsize=13, fontweight='bold', color=DARK_TEXT, pad=10)
    fig.tight_layout(); return fig_to_img(fig)


def chart_by_month(stats):
    if not stats["by_month"]: return None
    def mk(s):
        try: return datetime.strptime(s, "%b/%Y")
        except: return datetime.min
    months = sorted(stats["by_month"].keys(), key=mk)
    values = [stats["by_month"][m] for m in months]
    if len(months) < 2: return None
    fig, ax = plt.subplots(figsize=(9, 3.5))
    fig.patch.set_facecolor(GRAY_BG); ax.set_facecolor(GRAY_BG)
    ax.fill_between(range(len(months)), values, alpha=0.25, color=BLUE)
    ax.plot(range(len(months)), values, color=BLUE, linewidth=2.5, marker='o',
            markersize=6, markerfacecolor='white', markeredgecolor=BLUE, markeredgewidth=2)
    ax.set_xticks(range(len(months)))
    ax.set_xticklabels(months, fontsize=8, color=MID_TEXT, rotation=30, ha='right')
    ax.tick_params(axis='y', colors=MID_TEXT, labelsize=8)
    ax.spines[['top','right']].set_visible(False); ax.spines[['left','bottom']].set_color('#DDD')
    ax.grid(axis='y', color='white', linewidth=1)
    ax.set_title('Mensagens por Mes', fontsize=13, fontweight='bold', color=DARK_TEXT, pad=10)
    ax.set_ylabel('Mensagens', color=MID_TEXT, fontsize=9)
    fig.tight_layout(); return fig_to_img(fig)


# ──────────────────────────────────────────────
# PDF DASHBOARD
# ──────────────────────────────────────────────
def generate_pdf(stats, output_path, source_filename=''):
    doc = SimpleDocTemplate(output_path, pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm, topMargin=2*cm, bottomMargin=2*cm)
    W = A4[0] - 3.6*cm
    styles = getSampleStyleSheet()

    S = lambda name, **kw: ParagraphStyle(name, parent=styles['Normal'], **kw)
    title_s   = S('T', fontSize=22, textColor=colors.HexColor(TEAL), spaceAfter=4,
                  alignment=TA_CENTER, fontName='Helvetica-Bold')
    sub_s     = S('Su', fontSize=10, textColor=colors.HexColor(MID_TEXT), spaceAfter=2, alignment=TA_CENTER)
    section_s = S('Se', fontSize=13, textColor=colors.HexColor(TEAL), spaceBefore=14,
                  spaceAfter=6, fontName='Helvetica-Bold')
    val_s     = S('Va', fontSize=20, textColor=colors.HexColor(DARK_TEXT),
                  fontName='Helvetica-Bold', alignment=TA_CENTER)
    clabel_s  = S('CL', fontSize=8, textColor=colors.HexColor(MID_TEXT), alignment=TA_CENTER)
    footer_s  = S('Fo', fontSize=7.5, textColor=colors.HexColor(MID_TEXT),
                  alignment=TA_CENTER, spaceBefore=4)

    story = []
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")

    # Header
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("WhatsApp Chat Analyzer", title_s))
    if source_filename:
        story.append(Paragraph(f"Arquivo: {os.path.basename(source_filename)}", sub_s))
    story.append(Paragraph(f"Gerado em {now_str}", sub_s))
    story.append(HRFlowable(width=W, thickness=2, color=colors.HexColor(GREEN), spaceAfter=10))

    # Cards resumo
    story.append(Paragraph("Resumo Geral", section_s))
    dur_str = per_str = "—"
    if stats["first_message"] and stats["last_message"]:
        f = stats["first_message"]["datetime"]; l = stats["last_message"]["datetime"]
        dur_str = f"{(l-f).days} dias"
        per_str = f"{f.strftime('%d/%m/%Y')} - {l.strftime('%d/%m/%Y')}"
    n_auth = len(stats["per_author"])
    days = max(1, (stats["last_message"]["datetime"]-stats["first_message"]["datetime"]).days
               if stats["first_message"] and stats["last_message"] else 1)
    apd = stats["total_messages"] / days

    cw = W/4
    card_data = [
        [Paragraph(f"{stats['total_messages']:,}", val_s),
         Paragraph(f"{stats['total_words']:,}", val_s),
         Paragraph(f"{stats['total_media']:,}", val_s),
         Paragraph(f"{n_auth}", val_s)],
        [Paragraph("Mensagens", clabel_s), Paragraph("Palavras", clabel_s),
         Paragraph("Midias", clabel_s),    Paragraph("Participantes", clabel_s)],
        [Paragraph(per_str, clabel_s), Paragraph(dur_str, clabel_s),
         Paragraph(f"{apd:.1f}/dia", clabel_s), Paragraph("", clabel_s)],
    ]
    ct = Table(card_data, colWidths=[cw]*4, rowHeights=[1.0*cm, 0.5*cm, 0.4*cm])
    ct.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,-1), colors.HexColor(GRAY_BG)),
        ('BACKGROUND',(0,0),(0,0),   colors.HexColor(LIGHT_GREEN)),
        ('BACKGROUND',(1,0),(1,0),   colors.HexColor('#E8F4FD')),
        ('BACKGROUND',(2,0),(2,0),   colors.HexColor('#FFF3E0')),
        ('BACKGROUND',(3,0),(3,0),   colors.HexColor('#F3E5F5')),
        ('ALIGN',(0,0),(-1,-1),'CENTER'), ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
        ('BOX',(0,0),(0,-1),0.5, colors.HexColor(GREEN)),
        ('BOX',(1,0),(1,-1),0.5, colors.HexColor(BLUE)),
        ('BOX',(2,0),(2,-1),0.5, colors.HexColor(ORANGE)),
        ('BOX',(3,0),(3,-1),0.5, colors.HexColor('#9B59B6')),
        ('TOPPADDING',(0,0),(-1,-1),6), ('BOTTOMPADDING',(0,0),(-1,-1),4),
        ('LEFTPADDING',(0,0),(-1,-1),4), ('RIGHTPADDING',(0,0),(-1,-1),4),
    ]))
    story.append(ct); story.append(Spacer(1, 0.4*cm))

    # Grafico 1: barras participantes
    story.append(Paragraph("Mensagens por Participante", section_s))
    story.append(RLImage(chart_bar_authors(stats), width=W, height=min(W*0.45, 7*cm)))
    story.append(Spacer(1, 0.3*cm))

    # Graficos 2+3: pie + weekday
    half = (W - 0.4*cm) / 2
    side = Table([[RLImage(chart_pie_authors(stats), width=half, height=half*0.85),
                   RLImage(chart_by_weekday(stats),  width=half, height=half*0.85)]],
                 colWidths=[half, half])
    side.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
                               ('LEFTPADDING',(0,0),(-1,-1),2),('RIGHTPADDING',(0,0),(-1,-1),2)]))
    story.append(side); story.append(Spacer(1, 0.3*cm))

    # Grafico 4: horas
    story.append(Paragraph("Atividade por Hora do Dia", section_s))
    story.append(RLImage(chart_by_hour(stats), width=W, height=W*0.35))

    # Grafico 5: mensal
    buf_m = chart_by_month(stats)
    if buf_m:
        story.append(Paragraph("Evolucao Mensal", section_s))
        story.append(RLImage(buf_m, width=W, height=W*0.35))

    # Pagina 2
    story.append(PageBreak())
    story.append(Paragraph("Top 15 Palavras Mais Usadas", section_s))
    buf_w = chart_top_words(stats)
    if buf_w:
        story.append(RLImage(buf_w, width=W*0.75, height=W*0.55))

    # Tabela de participantes
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Estatisticas por Participante", section_s))
    total = stats["total_messages"] or 1
    header = ['Participante','Mensagens','%','Palavras','Media/msg','Midias']
    tbl_data = [header]
    for author, d in sorted(stats["per_author"].items(), key=lambda x: -x[1]["messages"]):
        pct = d["messages"]/total*100
        avg = d["words"]/d["messages"] if d["messages"] else 0
        tbl_data.append([author[:30], f"{d['messages']:,}", f"{pct:.1f}%",
                          f"{d['words']:,}", f"{avg:.1f}", f"{d['media']:,}"])
    cws = [W*0.35, W*0.13, W*0.10, W*0.14, W*0.14, W*0.12]
    tbl = Table(tbl_data, colWidths=cws, repeatRows=1)
    tbl.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0), colors.HexColor(TEAL)),
        ('TEXTCOLOR',(0,0),(-1,0),  colors.white),
        ('FONTNAME',(0,0),(-1,0),   'Helvetica-Bold'),
        ('FONTSIZE',(0,0),(-1,0),   9),
        ('ALIGN',(1,0),(-1,-1),'CENTER'),
        ('FONTSIZE',(0,1),(-1,-1),  8.5),
        ('ROWBACKGROUNDS',(0,1),(-1,-1), [colors.white, colors.HexColor(GRAY_BG)]),
        ('GRID',(0,0),(-1,-1), 0.4, colors.HexColor('#DDD')),
        ('TOPPADDING',(0,0),(-1,-1),5), ('BOTTOMPADDING',(0,0),(-1,-1),5),
        ('LEFTPADDING',(0,0),(-1,-1),6), ('RIGHTPADDING',(0,0),(-1,-1),6),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
    ]))
    story.append(tbl)

    # Footer
    story.append(Spacer(1, 0.6*cm))
    story.append(HRFlowable(width=W, thickness=1, color=colors.HexColor('#DDD')))
    story.append(Paragraph(f"Relatorio gerado por WhatsApp Chat Analyzer — {now_str}", footer_s))

    doc.build(story)
    print(f"  PDF salvo: {output_path}")


# ──────────────────────────────────────────────
# JANELAS TKINTER
# ──────────────────────────────────────────────
def select_file():
    root = tk.Tk(); root.withdraw(); root.attributes('-topmost', True)
    path = filedialog.askopenfilename(
        title="Selecione a conversa exportada do WhatsApp",
        filetypes=[("Texto e CSV","*.txt *.csv"),("Texto","*.txt"),
                   ("CSV","*.csv"),("Todos","*.*")])
    root.destroy(); return path


def select_save_path(default_name):
    root = tk.Tk(); root.withdraw(); root.attributes('-topmost', True)
    path = filedialog.asksaveasfilename(
        title="Salvar dashboard PDF", defaultextension=".pdf",
        initialfile=default_name,
        filetypes=[("PDF","*.pdf"),("Todos","*.*")])
    root.destroy(); return path


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────
def main():
    print("\n  WhatsApp Chat Analyzer")
    print("  " + "-"*40)

    filepath = select_file()
    if not filepath:
        print("  Nenhum arquivo selecionado.")
        sys.exit(0)

    print(f"  Arquivo : {os.path.basename(filepath)}")
    print("  Carregando...")

    try:
        messages = load_file(filepath)
    except FileNotFoundError:
        print(f"  Arquivo nao encontrado: {filepath}")
        sys.exit(1)

    if not messages:
        root = tk.Tk(); root.withdraw()
        messagebox.showwarning("Atencao",
            "Nenhuma mensagem encontrada.\nVerifique se o arquivo e uma exportacao valida do WhatsApp.")
        root.destroy(); sys.exit(1)

    print(f"  {len(messages):,} mensagens carregadas.")
    stats = analyze(messages)
    print_report(stats)

    # Pergunta sobre PDF
    root = tk.Tk(); root.withdraw()
    gerar = messagebox.askyesno("Dashboard PDF",
        f"Analise concluida!\n{len(messages):,} mensagens, "
        f"{len(stats['per_author'])} participantes.\n\nDeseja gerar o dashboard em PDF?")
    root.destroy()

    if not gerar:
        print("  PDF nao gerado."); return

    base = os.path.splitext(os.path.basename(filepath))[0]
    pdf_path = select_save_path(f"{base}_dashboard.pdf")
    if not pdf_path:
        print("  Salvamento cancelado."); return

    print(f"\n  Gerando PDF...")
    generate_pdf(stats, pdf_path, source_filename=filepath)

    # Abre automaticamente
    import subprocess, platform
    try:
        if platform.system() == 'Darwin':   subprocess.run(['open', pdf_path])
        elif platform.system() == 'Windows': os.startfile(pdf_path)
        else:                                subprocess.run(['xdg-open', pdf_path])
    except Exception: pass

    root = tk.Tk(); root.withdraw()
    messagebox.showinfo("Pronto!", f"Dashboard salvo em:\n{pdf_path}")
    root.destroy()
    print("  Concluido!")


if __name__ == "__main__":
    main()
