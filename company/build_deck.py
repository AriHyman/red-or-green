"""Seed deck: 13 main slides, then an appendix. 13.33 x 7.5 in. Run: python build_deck.py    needs python-pptx. Pictures are real screenshots in investor/img.
Order: investor_model.py, recalculate in Excel, then this. Our own numbers come only from the workbook's "Deck figures" sheet, through n().
Numbers from outside sources or facts about the product are listed in begin() for each slide. Any other number on a slide stops the build.
If the deck is open in PowerPoint the new one is saved as 01_seed_deck_v5.pptx. After moving a slide run with --map and paste the result into SLIDES in investor_model.py."""
import json
import re
import sys
from pathlib import Path
import openpyxl
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches as I, Pt

H = Path(__file__).resolve().parent / 'investor'
C = {k: RGBColor.from_string(v) for k, v in dict(bg='B9DEDF', card='F8FCFB', ink='0A2B33', soft='3A575E', tint='DDEDEC', green='0A6B45', red='B8321D', blue='2455B5', gold='FFC72E', white='FFFFFF').items()}
P = Presentation(); P.slide_width, P.slide_height = I(13.333), I(7.5)
LAY = P.slide_layouts[5]                                              # title only


def text(s, x, y, w, h, items, size=16, color='ink', bold=False, anchor=MSO_ANCHOR.TOP, gap=6):
    b = s.shapes.add_textbox(I(x), I(y), I(w), I(h)); f = b.text_frame; f.word_wrap = True; f.vertical_anchor = anchor
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    for i, t in enumerate(items if isinstance(items, list) else [items]):
        t = t if isinstance(t, tuple) else (t, {})
        p = f.paragraphs[0] if i == 0 else f.add_paragraph(); r = p.add_run(); r.text = t[0]; o = t[1]; p.space_after = Pt(o.get('gap', gap))
        r.font.name = 'Calibri'; r.font.size = Pt(o.get('size', size)); r.font.bold = o.get('bold', bold); r.font.color.rgb = C[o.get('color', color)]
        if 'url' in o: r.hyperlink.address = o['url']
    return b


def card(s, x, y, w, h, fill='card'):
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(x), I(y), I(w), I(h)); c.adjustments[0] = min(.5, .14 / min(w, h)); c.fill.solid(); c.fill.fore_color.rgb = C[fill]; c.line.fill.background(); c.shadow.inherit = False
    return c


def slide(title, dark=False, notes='', tag=''):
    s = P.slides.add_slide(LAY); s.background.fill.solid(); s.background.fill.fore_color.rgb = C['ink' if dark else 'bg']
    t = s.shapes.title; t.left, t.top, t.width, t.height = I(.6), I(.45), I(12.1), I(.95); f = t.text_frame; f.word_wrap = True; f.vertical_anchor = MSO_ANCHOR.MIDDLE; f.margin_left = 0
    f.text = title; p = f.paragraphs[0]; p.alignment = 1; r = p.runs[0].font; r.name = 'Calibri'; r.size = Pt(34); r.bold = True; r.color.rgb = C['white' if dark else 'ink']
    s.notes_slide.notes_text_frame.text = notes
    if tag:
        text(s, .6, .22, 9, .3, tag, 13, 'gold' if dark else 'red', True)
    return s


def pic(s, name, x, y, h, alt):
    p = s.shapes.add_picture(str(H / 'img' / name), I(x), I(y), height=I(h)); p._element.nvPicPr.cNvPr.set('descr', alt); return p


def pill(s, x, y, w, label, fill, color='white', size=30, h=.75):
    c = card(s, x, y, w, h, fill); f = c.text_frame; f.text = label; p = f.paragraphs[0]; p.alignment = 2; r = p.runs[0].font; r.name = 'Calibri'; r.size = Pt(size); r.bold = True; r.color.rgb = C[color]; f.vertical_anchor = MSO_ANCHOR.MIDDLE


def table(s, x, y, widths, rows, size=14, rh=.5):
    t = s.shapes.add_table(len(rows), len(widths), I(x), I(y), I(sum(widths)), I(rh * len(rows))).table
    t._tbl.tblPr.set('bandRow', '0')
    for j, w in enumerate(widths): t.columns[j].width = I(w)
    for i, r in enumerate(rows):
        t.rows[i].height = I(rh)
        for j, v in enumerate(r):
            c = t.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = C['ink' if i == 0 else 'card']; c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.text_frame.text = v
            q = c.text_frame.paragraphs[0].runs
            if q: q[0].font.name = 'Calibri'; q[0].font.size = Pt(size); q[0].font.bold = i == 0 or j == 0; q[0].font.color.rgb = C['white' if i == 0 else 'ink']



BOOK = openpyxl.load_workbook(H / '06_investor_model.xlsx', data_only=True)
FIG = {r[0].value: (r[3].value, r[3].number_format, r[1].value) for r in BOOK['Deck figures'].iter_rows(min_row=5)}
WHO = json.loads((H.parent / 'founder.json').read_text(encoding='utf-8'))
BAL = json.loads((H / 'balance_test.json').read_text())                       # roles/balance_test.py, rules written before it ran
used, keys, OUTSIDE = [], [], []                                              # one entry for each slide
NUM = r'\d[\d,]*(?:\.\d+)?'


def begin(outside=''):
    """Start a slide. outside: numbers on it that come from a linked source or are plain facts."""
    used.append(set()); keys.append([]); OUTSIDE.append(outside)


def n(key, style=None):
    """One figure, formatted. style: 'k' thousands, 'm' millions, 'abs' no sign."""
    v, f, _ = FIG[key]
    assert v is not None, f'{key} is empty: recalculate the workbook in Excel first'
    if isinstance(v, str):
        out = v
    else:
        neg, a = '-' if v < 0 and style != 'abs' else '', abs(v) + 1e-9        # round halves up, as Excel does
        if style == 'k': out = f'{neg}${a / 1000:,.0f}K' if a > 1 else '$0'
        elif style == 'm': out = f'{neg}${a / 1e6:,.1f} million'.replace('.0 ', ' ')
        elif '%' in f: out = f'{neg}{100 * a:.{len(f.split(".")[1]) - 1 if "." in f else 0}f}%'
        elif '$' in f: out = f'{neg}${a:,.2f}' if '.00' in f else f'{neg}${a:,.0f}'
        else: out = f'{neg}{a:,.{len(f.split(".")[1]) if "." in f else 0}f}'
    used[-1].add(out); keys[-1].append(key); return out


def bal(who_, w, q, f='{}'):
    out = f.format(BAL[who_][w][q] if w else BAL[who_][q]); used[-1].add(out); return out


def who(key, ask):
    return WHO.get(key) or f'[{ask}]'


TBC = 'To be confirmed'
APX = 'APPENDIX'
NOT = 'APPENDIX: NOT PART OF THE BASE PLAN'


def ver(): return f'Model version {n("version")}.'


def note(s, y, t, size=12): text(s, .6, y, 12.1, .5, t, size, 'soft', gap=0)


def banner(s, y, t, size=17, h=.75, fill='ink', color='white'): card(s, .6, y, 12.1, h, fill); text(s, .95, y, 11.4, h, t, size, color, True, MSO_ANCHOR.MIDDLE)


def src(*pairs): return [(a, dict(url=u)) for a, u in pairs]


# 1
begin('2026')
s = slide('A daily market game, sold to clubs first', True, 'One breath: a ten-second daily game with pretend money. Clubs pay for private leagues. After three leagues have paid and finished, partners pay for the same software under their own name. There are no customers yet. This is not a product that helps people make money in the market, and do not let anyone hear it that way.')
s.shapes.title.top, s.shapes.title.width, s.shapes.title.height = I(2.4), I(7.9), I(1.5)
pill(s, .6, 1.4, 1.75, 'Red', 'red'); text(s, 2.55, 1.53, .6, .6, 'or', 26, 'white', True); pill(s, 3.2, 1.3, 2.15, 'Green', 'green')
text(s, .6, 4.1, 7.6, 2.9, ["Guess tomorrow's market with pretend money. One call a day, against friends.", 'Paid leagues first. Then software for partners. Nobody has paid yet.', f'Pre-seed, {n("raise")}. December 2026.', f'{who("name", "FOUNDER NAME")}  |  {who("email", "EMAIL")}', ('Free to play, pretend money only: no pay-in, no prize, no cash-out. Other players in the picture are simulated.', dict(size=14))], 18, 'bg')
pic(s, 'pick.png', 9.0, .55, 6.4, 'The game on a phone: choosing a call with pretend money')
# 2
begin('25,000 4 2026 20 2027 5 9 26-10 5,000 300')
s = slide('Fast trading is opening to small accounts, broker by broker', notes='FINRA ended the pattern day trader label and its $25,000 minimum on June 4, 2026. Brokers may phase the change in until October 20, 2027, so do not say that anyone can do it now. The options figure covers trades around company announcements. The StockTrak price is a list price, not proof of sales. We have not measured whether our game teaches anything, so do not claim it does.')
for i, (k, a, b, col) in enumerate([('What is changing', '$25,000 minimum is going', 'FINRA ended the rule on June 4, 2026. Brokers may phase the change in until October 20, 2027.', 'green'), ('What it can cost', '5% to 9% lost', 'The average loss when ordinary investors bought options around company news.', 'red'),
                                    ('What groups buy', '$5,000 a year', "StockTrak's list price for a site licence with up to 300 pretend-money accounts.", 'blue')]):
    x = .6 + i * 4.13; card(s, x, 1.75, 3.85, 3.35); pill(s, x + .3, 2.05, 2.6, k, col, size=18, h=.5); text(s, x + .3, 2.8, 3.3, 2.2, [(a, dict(size=23, bold=True)), b], 16)
banner(s, 5.35, 'We sell groups a ten-second version: one daily call, pretend money, and friends on the same table.', 19, 1.1)
note(s, 6.65, src(('Sources: FINRA Regulatory Notice 26-10', 'https://www.finra.org/rules-guidance/notices/26-10'), ('Review of Finance, "Losing is optional"', 'https://academic.oup.com/rof/article-abstract/30/2/489/8301159'), ('StockTrak university prices, read December 29, 2026', 'https://www.stocktrak.com/?p=214522')), 11); OUTSIDE[-1] += ' 29'
# 3
begin('1 2 3 5 20')
s = slide('Make a call, see the day, challenge a friend', notes='Real screens from the working free game, which uses pretend money. Demo: play a five-day Blitz, show the reveal, send the challenge link to the person you are talking to.')
for i, (f, a, b, alt) in enumerate([('pick.png', '1. Call', 'Green, Red, Big move or no call. Each says what it can lose.', 'Choosing a call'), ('result.png', '2. See the day', 'What the call added or took away, next to the market.', 'A day result'),
                                    ('reveal.png', '3. Challenge', 'Blitz hides 5 or 20 real past days. A friend gets the same days.', 'Blitz reveal with the challenge button')]):
    x = .6 + i * 4.13; card(s, x, 1.65, 3.85, 4.6); pic(s, f, x + .2, 1.85, 4.2, alt).name = a; text(s, x + 2.35, 2.0, 1.4, 4.1, [(a, dict(size=18, bold=True)), b], 14)
text(s, .6, 6.5, 12.1, .4, 'Screens from the working free game. Pretend money. The other players shown are simulated.', 15, 'soft')
# 4
begin('55 20 1 2005 2026')
s = slide('The game: your balance holds the market, a call goes on top', notes='Say the failure first if asked: we wrote strict pass marks before the run and this structure missed them (roles/REGISTERED.txt, round 10). The free game uses it as a product choice, because the free game charges nothing to move. A real account would pay dealing costs, so the free-game columns do not apply to real money. A player who is right half the time finishes level with the market at best. We ran the free-game column twice and the results differ by one or two points. Nobody has shown they can be right on 55% of days. Appendix has every column.')
for i, (a, b, col) in enumerate([('No call', 'You match the market.', 'ink'), ('Green', 'Adds three strong stock funds, paid with a loan.', 'green'), ('Red', 'Sells your market holding for the day.', 'red'), ('Big move', 'Adds one-day options. Gains on a jump or a drop.', 'blue')]):
    y = 1.7 + i * 1.03; card(s, .6, y, 5.3, .92); pill(s, .8, y + .21, 1.5, a, col, size=17, h=.5); text(s, 2.5, y, 3.25, .92, b, 15, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.2, 1.62, 6.5, .4, 'Simulated players who finished ahead of the market', 16, bold=True)
table(s, 6.2, 2.05, [2.3, 1.4, 1.4, 1.4], [('Player', 'Free game, 20 days', 'Free game, 1 year', 'With costs, 1 year')] + [(a, n(f'h_{k}_free_20'), n(f'h_{k}_free_252'), n(f'h_{k}_tested_252')) for a, k in (('Picks at random', 'random'), ('Right half the time', '50'), ('Right 55% of days', '55'))], 15, .62)
text(s, 6.2, 4.75, 6.5, 1.1, 'Right half the time means level with the market at best. We have no evidence that anyone can be right on 55% of days.', 16)
banner(s, 5.95, 'This design failed our own strict test, which included costs. It is a game rule we chose, not a way to beat the market.', 17)
note(s, 6.85, 'Past days, 2005 to 2026, half the balance behind each call. The free game has no moving costs. A real account would, so its column is the last one. Not customer results.')
# 5
begin('40 20 1 2')
s = slide('One business: paid leagues first, then partner software', notes='One product, sold twice. Leagues prove that a group pays. Partner software is the same game under another name, and we do not offer it until three leagues have paid and finished. What a league leaves is before price data and other fixed costs. The data licence covers all leagues. University classes and company teams are later buyers of the same league.')
for i, (k, col, a, L_) in enumerate([('1. Private leagues', 'green', f'{n("league")} a round', ['For university investment clubs first.', '20 market days, up to 40 adults, their own table and invite links.', f'Leaves about {n("lg_left")} a round after card fee and support.', ('State: the game works. No league sold. Sales wait until an attorney clears paid leagues.', dict(bold=True))]),
                                     ('2. Partner software', 'blue', f'{n("setup")} setup, {n("partner")} a month', ['For credit unions, brokers, schools and finance media.', 'The same game under their name, three-month minimum.', f'Leaves about {n("cv_left")} a month after support and transfer fee.', ('State: starts after three leagues have paid and finished. No partner signed.', dict(bold=True))])]):
    x = .6 + i * 6.15; card(s, x, 1.7, 5.95, 4.3); pill(s, x + .3, 1.95, 3.0, k, col, size=19, h=.55); text(s, x + .3, 2.75, 5.35, 3.2, [(a, dict(size=25, bold=True, gap=10)), *L_], 17, gap=8)
banner(s, 6.2, 'Leagues are the test of whether groups pay. Partners are where the income comes from.', 18)
note(s, 7.02, f'Every price is a test price. {ver()}')
# 6
begin('2 6 10 35 2,637 1 5,000 300 8,000 1,000 29.95 19.95 3 900 50 1,600 100 18 500 751 4,186 2020 21 2026 30')
s = slide('Who buys, how long it takes and what they pay today', notes='The counts are official and the competitor prices are list prices, read December 29, 2026. List prices are not proof of sales. The last column is arithmetic, not a forecast: it says what a group could pay at most or at the share shown. Buying times are our estimates. The plan has the first partner in month 8, which is fast for a bank or credit union. We sell no course tool today, so the class row shows what a neighbouring market pays, not our income. StockTrak charges from $500 a month for a branded site and we ask $2,000: expect that question.')
table(s, .6, 1.62, [2.0, 1.95, 1.45, 3.45, 3.25], [('Buyer', 'Who says yes', 'Time to buy', 'What they pay for similar things', 'Arithmetic, a year'),
      ('University investment clubs', 'Club treasurer', '2 to 6 weeks', 'Member dues: $10 to $35 a semester at Arizona clubs', f'{n("mk_club", "k")} if all 2,637 four-year colleges ran two leagues'),
      ('Business classes', 'Professor or trading-room manager', '1 to 6 months', 'StockTrak: $5,000 a year for 300 accounts, $8,000 for 1,000. Per student $29.95 and up, $19.95 in summer', f'{n("mk_sim", "m")} if {n("mk_sim_sh")} of those colleges paid $5,000'),
      ('Company teams', 'Events or people lead', '1 to 3 months', 'Hosted game: $900 for 50 people, $1,600 for 100', 'Not counted'),
      ('Partners, such as credit unions', 'Head of digital or member education', '3 to 18 months', 'StockTrak branded site: from $500 a month, ready in about 2 weeks', f'{n("mk_cu", "m")} if {n("mk_cu_sh")} of the 751 larger ones paid our price. {n("mk_cu5", "k")} at $500 a month')], 13, .8)
banner(s, 5.75, f'Year 3 of our plan needs {n("y3_mon_n")} partners. That equals {n("mk_need")} of the 751 larger credit unions. We have contacted none.', 17, .7)
note(s, 6.55, 'Buying times are our estimates. The last column is arithmetic, not a forecast. Larger means over $500 million in assets, 751 of 4,186 credit unions.')
note(s, 6.88, src(('Sources: StockTrak, universities', 'https://www.stocktrak.com/?p=214522'), ('StockTrak, companies', 'https://www.stocktrak.com/corporate-pricing/')), 10)
text(s, 4.3, 6.88, 4.2, .5, src(('The Go Game, prices', 'https://www.thegogame.com/team-building-cost'), ('Eller College clubs, dues, undated', 'https://eller.arizona.edu/node/612')), 10, 'soft', gap=0)
text(s, 8.2, 6.88, 4.5, .5, src(('NCUA, credit unions, September 30, 2026', 'https://ncua.gov/files/publications/analysis/quarterly-data-summary-2026-Q3.pdf'), ('NCES, four-year colleges, 2020-21', 'https://nces.ed.gov/fastfacts/display.asp?id=1122')), 10, 'soft', gap=0)
# 7
begin('14 13 100 5 3 20 1 30 2')
s = slide('Proof: what counts, the target, and what we have today', notes='Be first to say there is no outside evidence. The last column stays empty until a dated report exists. Day 14: people who picked for their own market day 13 or 14, divided by everyone who made an account in the group, also people who never picked or deleted their account. The people who did not know the founder must also reach 30% by themselves. Days a player skipped are never counted. A partner counts once the setup fee and the first month are paid. The test in which people find bugs has 15 to 30 adults and is not evidence that people return. AI trial players are not users. The friends rule and the second-round target were set on December 29, 2026, before any test. All targets are guesses.')
table(s, .6, 1.65, [2.5, 6.0, 2.2, 1.4], [('What we must prove', 'Exactly what counts', 'Target', 'Today'),
      ('Not mostly friends', 'Main test: how many people knew the founder before it', 'At most 20% of 100+', 'None yet'),
      ('Active on day 14', 'Picked for market day 13 or 14, out of everyone who made an account', '30%, also without friends', 'None yet'),
      ('Challenges sent and finished', 'Links sent, and players whose friend finished the same days', '5 finished', 'None yet'),
      ('Leagues sold', f'Invoices paid at the posted {n("league")}. No discount, no free pilot', '3 from 20 talks', 'None yet'),
      ('A second round', 'A club that paid once pays the posted price again', '2 of the first 3', 'None yet'),
      ('Partner pilot', f'Signed by a named buyer: {n("setup")} plus {n("partner")} a month for 3 months, {n("pl_in")} in all', '1 paid', 'None yet')], 15, .58)
banner(s, 5.95, f'A partner pilot would leave about {n("pl_left")} after data rights and support. The buyer has no name yet.', 17, .7)
note(s, 6.78, 'We have a working game that only we have checked. No outside players, no income, no signed partner. Every target is a guess fixed before the test.', 14)
# 8
begin('100 14 30 3 20 6 1 2')
s = slide('What would change your mind', notes='These are the conditions a careful investor would set. We use them as our own milestones. If the investor has another one, write it down and add it. Under fewer than three paid leagues by the end of month 6 the cuts start by themselves.')
table(s, .6, 1.65, [3.6, 4.6, 3.9], [('The doubt', 'The milestone that answers it', 'If we miss it'),
      ('Is it only friends playing?', '100+ adults, at most 20% know the founder', 'We do not call it proof'),
      ('Do people come back?', '30% active on day 14', 'We change the game or stop'),
      ('Will a club pay the posted price?', f'3 paid invoices at {n("league")} from 20 talks', 'Cuts start after month 6'),
      ('Will they pay twice?', '2 of the first 3 clubs buy a second round', 'None of 3: we stop selling leagues'),
      ('Is there a real partner?', f'One signed pilot, {n("pl_in")}, named buyer', f'{n("u_rm")} of legal money stays locked'),
      ('Are the rights clear?', 'Written answers: ownership, notices, prices', 'Nobody outside is invited'),
      ('Can one founder do this?', 'Weekly hours and a named adviser, in writing', 'You should not invest')], 15, .56)
banner(s, 6.32, 'Hold us to this list. We report each line with counts, also when it fails.', 17, .7)

# charts
def tidy(ch, lo=None, hi=None):
    ch.has_title = False; ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
    if lo is not None: ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = lo, hi
    ca = ch.category_axis; ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW; ca.tick_labels.font.size = Pt(14); ca.tick_labels.font.color.rgb = C['ink']; ca.format.line.color.rgb = C['soft']
    pl = ch.plots[0]; pl.has_data_labels = True; d = pl.data_labels; d.number_format = '#,##0;-#,##0'; d.number_format_is_linked = False; d.position = XL_LABEL_POSITION.OUTSIDE_END; d.font.size = Pt(14); d.font.bold = True; d.font.color.rgb = C['ink']
    for x in pl.series: x.invert_if_negative = False
    [e.set('val', '0') for e in ch._chartSpace.iter('{http://schemas.openxmlformats.org/drawingml/2006/chart}invertIfNegative')]
    return pl


# 9
begin('1 2 3')
s = slide('The base plan: leagues and partners only', notes='Targets, not forecasts: nobody has paid yet. Year 1 is the monthly plan in the workbook. Years 2 and 3 rest on guesses for partners and leagues, each in its own labelled cell. No income from real money is in here. The plan does carry the real-money legal cost, because it is released once three leagues and one partner have paid: in the plan that is $20,000 in year 1 and $10,000 in year 2. Costs in year 3 include one hire and a normal founder salary.')
v = lambda q: [round(FIG[f'{q}{j}'][0] / 1000) for j in (1, 2, 3)]
for q in ('b_inc', 'b_cost', 'b_pl'):
    for j in (1, 2, 3): n(f'{q}{j}', 'k')
card(s, .6, 1.7, 7.7, 4.85); text(s, .9, 1.88, 7.1, .4, '$ thousands a year', 16, bold=True)
d = CategoryChartData(number_format='0'); d.categories = ['Year 1', 'Year 2', 'Year 3']
for a, q in (('Income', 'b_inc'), ('Costs', 'b_cost'), ('Profit or loss', 'b_pl')): d.add_series(a, v(q))
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(.75), I(2.25), I(7.4), I(4.2), d).chart; pl = tidy(ch); pl.gap_width = 50; pl.overlap = -5; ch.has_legend = True; ch.legend.include_in_layout = False; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.font.size = Pt(13); ch.legend.font.color.rgb = C['ink']
for x, col in zip(pl.series, ('blue', 'ink', 'green')): x.format.fill.solid(); x.format.fill.fore_color.rgb = C[col]
card(s, 8.6, 1.7, 4.1, 4.85, 'ink')
text(s, 8.9, 1.92, 3.55, 4.5, [('What it rests on', dict(size=20, bold=True, color='gold', gap=8)), (f'Year 3: {n("y3_mon_n")} partners on average and {n("y3_lg_n")} league rounds', dict(gap=8)), (f'Prices: {n("league")} a league, {n("partner")} a month for a partner', dict(gap=16)), ('What is weak in it', dict(size=20, bold=True, color='gold', gap=8)), ('Nobody has paid at either price', dict(gap=8)), (f'{n("b_other3", "k")} of year 3 income comes from products that are not built. Without them year 3 makes about {n("b_without3", "k")}', dict(gap=0))], 16, 'white')
note(s, 6.72, f'Targets, not forecasts. No income from real money is included. {ver()}', 14)
# 10
begin('3')
s = slide('How year 3 adds up', notes='The table is the sheet How year 3 adds up. Costs before the hire are what the company costs with the founder\'s planned pay. That is why 6 partners are enough to cover a month before the hire and 13 are needed after it. The plan has 11 partners on average in year 3, fewer than 13, so leagues, setup fees and the products that are not built fill the gap.')
row = lambda a, h, k: (a, h, n(k))
table(s, .6, 1.62, [3.5, 3.2, 1.4], [('Year 3', 'How', 'Amount'), row('Partners', f'{n("y3_mon_n")} x {n("y3_mon_each")}', 'y3_mon'), row('New partner setups', f'{n("y3_set_n")} x {n("y3_set_each")}', 'y3_set'), row('Leagues', f'{n("y3_lg_n")} x {n("y3_lg_each")} on average', 'y3_lg'), row('Player plan and sponsors', 'Not built', 'y3_ot'), row('Card and transfer fees', '', 'y3_fee'), row('Income after fees', '', 'y3_inc'),
      row('Costs before the year 3 hire', 'Running costs and support', 'y3_pre'), row('The hire and founder pay', 'Starts in year 3', 'y3_hire'), row('Profit', '', 'y3_pl'), row('Profit without what is not built', '', 'y3_wo')], 15, .445)
card(s, 9.0, 1.62, 3.7, 4.9, 'ink')
text(s, 9.3, 1.85, 3.15, 4.6, [('Partners that cover a month', dict(size=19, bold=True, color='gold', gap=10)), (f'{n("cv_n")} before the hire', dict(size=24, bold=True, gap=2)), (f'Costs of {n("cv_cost")} a month', dict(gap=12)), (f'{n("cv_n3")} after the hire', dict(size=24, bold=True, gap=2)), (f'Costs of {n("cv_cost3")} a month', dict(gap=12)), f'Each partner leaves {n("cv_left")} a month after support and transfer fee.'], 16, 'white')
note(s, 6.72, f'Targets. Nobody has paid yet. The league average mixes two test prices. {ver()}', 14)
# 11
begin('18 6 30,000 5')
s = slide('If sales miss, we know what we cut', notes=f'The same 18 months in four versions, with no real-money income in any of them. In the plan the one-off setup fees help month 15. Repeat income alone covers costs from month 16. The check is at the end of month 6: fewer than three paid leagues starts the cuts. The founder is not paid before three leagues have paid, so there is no pay to cut. The cuts stop contract development and cut sales spending by two thirds. Cutting sales spending could also lower sales, which is why we show cuts only against no sales. The $30,000 for real-money legal work is not released in the two no-sales versions. The row on how long the money lasts counts it as running money. The row below leaves it untouched.')
N = lambda c, q: 'Not in 18 months' if 'not in' in str(FIG[f'{c}_{q}'][0]) else f'Month {n(f"{c}_{q}")}'
E = lambda c, q='lasts': 'No end in this plan' if 'no end' in str(FIG[f'{c}_{q}'][0]) else 'Over 5 years' if n(f'{c}_{q}') and FIG[f'{c}_{q}'][0] > 60 else f'{n(f"{c}_{q}")} months'
cs = ('plan', 'half', 'none', 'nonecut')
BUILT = 'after month 18' if 'not in' in str(FIG['plan_built'][0]) else f'from month {n("plan_built")}'
table(s, .6, 1.65, [4.1, 2.0, 2.0, 2.0, 2.0], [('First 18 months', 'Plan', 'Half the sales', 'No sales', 'No sales, with cuts'), ('Income after fees', *(n(f'{c}_inc18', 'k') for c in cs)), ('First profitable month', *(N(c, 'first') for c in cs)), ('Profitable on repeat income', *(N(c, 'repeat') for c in cs)),
      ('Profit or loss in month 18', *(n(f'{c}_pl18') for c in cs)), ('Cash left after month 18', *(n(f'{c}_cash18', 'k') for c in cs)), ('How long the money lasts', *(E(c) for c in cs)), (f'The same, {n("u_rm")} legal money untouched', *(E(c, 'lastsx') for c in cs))], 15, .51)
banner(s, 5.9, f'Fewer than three paid leagues by the end of month 6: we cut {n("cut_saves")} a month and stay on leagues.', 17)
note(s, 6.78, f'The plan counts a player plan and sponsors that are not built. Without them repeat income covers costs {BUILT} and month 18 cash is about {n("plan_builtcash", "k")}. {ver()}', 13)
# 12
begin()
s = slide('One founder, and the gaps still open', notes='Fill in company/founder.json and rebuild. Name an adviser only after they have agreed in writing to the role.')
card(s, .6, 1.75, 5.6, 4.95); text(s, .95, 1.98, 4.95, 4.6, [(who('name', 'FOUNDER NAME'), dict(size=26, bold=True, gap=2)), (f'Founder. {who("degree_and_year", "DEGREE")}, {who("school", "SCHOOL")}, {who("class_year", "YEAR")}', dict(gap=8)), (who('experience', 'EXPERIENCE: jobs, clubs, projects'), dict(gap=8)), ('Built the game, its ledger and daily settlement with AI coding tools.', dict(gap=10)), ('Hours a week on this company', dict(bold=True, size=18, gap=2)), (WHO.get('weekly_hours') or TBC, dict(gap=10, color='ink' if WHO.get('weekly_hours') else 'red', bold=True)), ('Why this problem', dict(bold=True, size=18, gap=2)), who('why_this_problem', 'WHY YOU UNDERSTAND THIS PROBLEM')], 15)
adv = WHO.get('fintech_adviser') or TBC
table(s, 6.5, 1.75, [1.75, 2.1, 2.35], [('Job', 'Today', 'Filled by'), ('Product', 'Founder', 'Founder'), ('Engineering', 'Founder', 'Part-time developer'), ('Fintech or broker adviser', adv, WHO.get('fintech_adviser_role') or 'Role to be confirmed'), ('Law', WHO['legal_adviser'] or TBC, 'Fintech attorney, first hire'), ('Compliance', WHO['compliance_adviser'] or TBC, 'Outside adviser'), ('Security', WHO['security_reviewer'] or TBC, 'Outside review'), ('Partner sales', WHO['partnerships_lead'] or 'Founder', 'Founder, then a hire')], 14, .619)
# 13
begin('2 20 100 1 30 14')
s = slide(f'{n("raise")} to prove people return and groups pay', True, f'Every amount is in the workbook, Use of funds sheet. Legal, data, insurance and security amounts are estimates until quotes arrive. The last line but one is held back: it is released only after three paid leagues and one paid partner. In the plan that is month 9, so {n("u_rm1")} is spent in year 1 and {n("u_rm2")} is carried into year 2. If the gate is never met it is not spent on real-money work. The data amount does not include a Cboe licence for VIX. Nobody has quoted one for a game. One Cboe page shows an estimate of $1,500 a month for sending its index feed to outsiders, which would add $18,000 a year. If it costs that, we drop the Big move call. The founder is paid only from the month after three leagues have paid. The attorney chooses the fundraising route and must approve this slide before anyone sees it.')
U = [('Founder and payroll tax', 'u_founder', 'Starts only after three leagues have paid'), ('Legal and formation', 'u_legal', 'Clear ownership, approved terms'), ('Development', 'u_dev', 'Fixes, then what a paying partner needs'), ('Sales and growth', 'u_growth', 'A test group of 100 or more adults'), ('Data, hosting, insurance', 'u_data', 'The right to show prices'), ('Security review', 'u_sec', 'An outside report'), ('Kept for year 2', 'u_keep', 'Time to finish'), ('Held back', 'u_rm', 'Real-money legal work. Locked until three leagues and one partner have paid')]
assert round(sum(FIG[k][0] for _, k, _ in U)) == round(FIG['raise'][0])
table(s, .6, 1.65, [2.6, 1.2, 4.6], [('Use', 'Amount', 'What it must produce')] + [(a, n(k), b) for a, k, b in U] + [('Total', n('raise'), '')], 14, .47)
text(s, 9.4, 1.65, 3.4, 5.2, [('Terms', dict(size=20, bold=True, color='gold', gap=8)), 'Post-money SAFE', f'{n("cap", "m")} cap', (f'{n("dilution")} to investors, before later rounds and any option pool', dict(gap=16)), ('We raise again when', dict(size=20, bold=True, color='gold', gap=8)), '30% of 100+ people are active on day 14', 'Three leagues have paid and two bought again', ('One named partner has paid', dict(gap=16)), (f'{who("name", "FOUNDER NAME")}  |  {who("email", "EMAIL")}', dict(bold=True, size=14))], 16, 'white', gap=6)
text(s, .6, 6.72, 8.4, .6, f'Legal, data, insurance and security are estimates. Not included: a Cboe licence for volatility data, no quote yet. {ver()} For discussion. Not an offer to sell securities.', 13, 'bg')

# 14, appendix from here
begin('40')
s = slide('Alternatives, and what could stop us', notes='Free market-guessing games exist, and so do full simulators. Our difference is small and can be copied. The only lead we can build is clubs that use it, league history and signed partners.', tag=APX)
table(s, .6, 1.75, [2.5, 2.5, 2.7], [('Alternative', 'What it does well', 'Where we differ'), ('StockTrak', 'Full trading simulator for schools', 'Ten seconds a day, not a course'), ('TickerOne, Bulliq', 'Free market guesses', 'Private leagues under a club\'s own name'), ('CME student challenge', 'Free, with a known name', 'A club can start any month, with its own table'), ('Kalshi, Polymarket', 'Real money, many topics', 'Pretend money, seasons and friends')], 15, .84)
card(s, 8.6, 1.75, 4.1, 4.2, 'ink'); text(s, 8.9, 1.98, 3.55, 3.9, [('What could stop us', dict(size=20, bold=True, color='gold', gap=8)), 'People do not come back.', 'Clubs like it but do not pay.', 'Partners take longer to buy than our money lasts.', 'A university, employer or data owner claims part of the work.', 'A larger app copies it. Nothing stops them today.'], 16, 'white', gap=8)
banner(s, 6.15, 'Our lead has to be earned: clubs that use it, league history and signed partners. We have none of these yet.', 17)
OUTSIDE[-1] = ''
# 15
begin('55 20 1 2005 2026 50 0.08 0.50 20,000')
s = slide('The simulation in full: old game and new game', notes='Source: roles/round10.json for the old game and the version with costs. The last two pairs of columns come from the same code with charges removed, recorded in company/investor/home_test.json. We ran the last pair a second time and got 45% and 40%, 49% and 47%, 61% and 83%. The pass marks were written before the run and the new structure missed them, mainly for a player right half the time. It was not adopted as a strategy. The free game uses it as a product choice.', tag=NOT)
T4 = [('old', 'Old game'), ('tested', 'New game, costs as tested'), ('fees_off', 'New game, our two fees removed'), ('free', 'New game, no moving costs')]
text(s, .6, 1.5, 12.1, .4, 'Share of simulated players who finished ahead of the market', 16, bold=True)
table(s, .6, 1.95, [3.7, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4], [('', 'Random, 20 days', 'Random, 1 year', 'Right half, 20 days', 'Right half, 1 year', 'Right 55%, 20 days', 'Right 55%, 1 year')] + [(b, *(n(f'h_{p}_{a}_{t_}') for p in ('random', '50', '55') for t_ in ('20', '252'))) for a, b in T4], 15, .62)
card(s, .6, 5.25, 5.9, 1.4); text(s, .9, 5.36, 5.35, 1.25, [('It failed', dict(size=18, bold=True, gap=3)), 'We wrote the pass marks first. The new structure missed them. The free game uses it as a product choice.'], 15)
card(s, 6.8, 5.25, 5.9, 1.4, 'ink'); text(s, 7.1, 5.36, 5.35, 1.25, [('What it does not show', dict(size=18, bold=True, color='gold', gap=3)), 'That anyone can be right on 55% of days. The last row does not apply to real money, which would pay dealing costs.'], 15, 'white')
note(s, 6.8, '20,000 stretches of past days, 2005 to 2026, half the balance behind each call. Costs as tested: 0.08% a move, dealing costs and 0.50% a year. Not customer results.')
# 16
begin('1,000 55 1 20 2005 2026 0.08 0.50 16 2020')
s = slide('What a player can lose in the new game', notes='The version with costs, which is the harsher one. The game money is pretend. The worst day is a Green call with half the balance on March 16, 2020: the market fell about 11% and the call lost about 7% more. Holding the market would have done better than every player here on the typical result, even one right on 55% of days.', tag=NOT)
table(s, .6, 1.7, [3.7, 2.1, 2.1, 2.1, 2.1], [('$1,000 of pretend money, one year', 'Typical ending', 'Ended lower', 'Bad case, 1 in 20', 'Typical deepest fall')] + [(a, *(n(f'g_{k}_{q}') for q in ('typ', 'low', 'bad', 'fall'))) for a, k in (('Picks at random', 'random'), ('Right half the time', '50'), ('Right 55% of days', '55'), ('No calls, holds the market', 'mkt'))], 16, .62)
card(s, .6, 5.05, 5.9, 1.5); text(s, .9, 5.18, 5.35, 1.3, [('What this means', dict(size=18, bold=True, gap=4)), 'With costs, making no calls gave the best typical result and the smallest fall. Calls add risk.'], 16)
card(s, 6.8, 5.05, 5.9, 1.5, 'ink'); text(s, 7.1, 5.18, 5.35, 1.3, [('The worst day', dict(size=18, bold=True, color='gold', gap=4)), f'March 16, 2020: $2,500 with half behind Green would have lost {n("us_worst", "abs")}.'], 16, 'white'); OUTSIDE[-1] += ' 2,500'
note(s, 6.75, 'Past days, 2005 to 2026, half the balance behind each call, with 0.08% a move, dealing costs and 0.50% a year. Pretend money. Not customer results.')
# 17
begin('250 29 2026 28 80 75 1 95 07')
s = slide('The frozen test: rules published before any result', notes='The full protocol is company/investor/07_test_protocol.md, dated December 29, 2026. The log was still empty when it was written. The test covers the three frozen pools. The new free game uses the same Green list, but a plain market sale for Red and smaller options for Big move, so this is not a test of the new game. 250 sessions can show whether a pool does its job on its own kind of day. They are too few to prove a small average gain.', tag=NOT)
table(s, .6, 1.65, [2.7, 9.4], [('Part', 'Rule'), ('What is tested', 'Green, Red and Big move, frozen on December 28, 2026. The rule files are fingerprinted'), ('How long', '250 market sessions from December 29, 2026. No result is judged earlier'), ('Written first', 'The planned holdings are saved before each session. A saved row is never changed'), ('Costs', 'The stricter set: wider spreads, borrowing, no interest on short sales, a full day between signal and trade'),
      ('Does its job', 'Green and Red gain on 80% or more of their own days. Big move on 75% or more of days that move 1%'), ('Beats the market', 'Only if the whole 95% range of the daily difference is above zero'), ('Stops', 'A rule file changes, five sessions are lost, or the price source ends. Never because of the results')], 15, .55)
banner(s, 6.25, 'Results so far: none. The log is empty. A result under 250 sessions will not be used as a claim.', 17, .7)
note(s, 7.02, 'This tests the frozen pools, not the new free game. Full rules: 07_test_protocol.')
# 18
begin('1x 99 2005 2026 2023 1.5')
s = slide('The frozen pools can lose a lot', notes='At 1x, no borrowing, after strict costs. Deepest fall means from the highest point to the lowest point after it. These years were seen when the rules were chosen, so they flatter the pools. Red and Big move are for single days. Big move has under four years of data and uses modelled option prices. The earlier game put the balance in one of these pools. The new game does not.', tag=NOT)
D = lambda k, q: n(f't_{k}_{q}')
table(s, .6, 1.7, [2.0, 1.7, 1.7, 1.7, 1.7, 1.7, 1.6], [('If held every day', 'Right day', 'Wrong day', 'A year', 'Worst day', 'Deepest fall', 'One-year holds that lost')] + [(a, '+' + n(f'c_{c_}_right'), n(f'c_{c_}_wrong'), ('+' if FIG[f't_{k}_year'][0] > 0 else '') + D(k, 'year'), D(k, 'worst'), 'Over 99%' if FIG[f't_{k}_fall'][0] < -.99 else D(k, 'fall'), D(k, 'l252')) for a, k, c_ in (('Green', 'green', 'green'), ('Red', 'red', 'red'), ('Big move', 'vol', 'vol'), ('Market', 'spy', 'market'))], 16, .66)
banner(s, 5.3, 'In these tests holding the market paid more than each of our pools and fell less at its deepest. The pools are game pieces, not investments.', 17, .9)
note(s, 6.45, 'Tests on past days at 1x, after strict costs. Green, Red and Market 2005 to 2026. Big move from April 2023, with modelled option prices. The rules were chosen after seeing these years. Not customer results.', 13)
# 19
begin('80 20 1,000 1 1x')
s = slide('Idea on file: 80% invested, 20% to play', notes='Planned as an idea, not built. The split was fixed before the test ran (roles/REGISTERED.txt, round 8). It was tested with the earlier game, where money sat in a pool. The daily call still costs a random player money: just holding the market did better. We also earn less per dollar. How we describe it affects which law applies, so the attorney has to approve the wording.', tag=NOT)
mk = '$' + str(json.loads((H / 'strict_test.json').read_text())['players']['S&P 500, held']['bad_1_in_20']); used[-1].add(mk)
card(s, .6, 1.7, 5.95, 1.55); pill(s, .9, 1.92, 2.3, '80% invested', 'ink', size=18, h=.45); text(s, .9, 2.5, 5.4, .7, 'Holds the whole US market and stays there.', 16)
card(s, 6.75, 1.7, 5.95, 1.55); pill(s, 7.05, 1.92, 2.3, '20% to play', 'green', size=18, h=.45); text(s, 7.05, 2.5, 5.4, .7, 'Follows the daily pick: up, down or a big move.', 16)
table(s, .6, 3.45, [4.3, 2.6, 2.6, 2.6], [('A random player, one year, $1,000 to start', 'All of it on picks', '80 and 20', 'Market only'), ('Typical ending balance', n('p_rand'), '$' + bal('random', '20', 'typical', '{:,}'), n('p_spy')), ('Players who ended lower', n('p_rand_lose'), bal('random', '20', 'lose', '{}%'), n('p_spy_lose')),
      ('Unlucky player, 1 in 20', '$' + bal('random', '100', 'bad_1_in_20', '{:,}'), '$' + bal('random', '20', 'bad_1_in_20', '{:,}'), mk), ('We keep, moderate fees', n('m_keep'), '$' + bal('we keep, slice 20', None, 'keep', '{:.2f}'), 'Nothing')], 15, .5)
need = f"${FIG['x_total_plan'][0] / BAL['we keep, slice 20']['keep'] / 1000:.0f} million"; used[-1].add(need)
banner(s, 6.1, f'Players keep more and we earn less. Real money would then need about {need} of player money, not {n("r_even", "m")}.', 16, .7)
note(s, 6.9, 'Not built. Tests on past days at 1x with the earlier game, after strict costs. The split was set before the test ran. Not customer results.')
# 20
begin('2,500 50 0.07 1 0.5 2005 2026 16 2020')
s = slide('The same $2,500 for one day, side by side', notes='Same account, same day, all of it exposed on both sides. On Kalshi $2,500 buys 4,830 contracts at 50 cents with the general fee, 0.07 x contracts x price x (1 - price), inside the $2,500. Kalshi lists a separate, lower fee table for some S&P 500 markets, which we do not use here. On our side the balance holds the market and half of it stands behind a Green call. The game is pretend money, so our column shows what the same day did in the tests, not money anyone made. Say the upside out loud: Kalshi pays far more when you are right.', tag=NOT)
table(s, .6, 1.7, [3.5, 4.3, 4.3], [('$2,500 for one day', 'Kalshi, 50 cent contract', 'Our new game, pretend money'), ('What it buys', f'{n("ka_contracts")} contracts', '$2,500 in the market, half of it behind a Green call'), ('Fee', n('ka_fee'), f'$0. About {n("us_fee_real")} in a real account'), ('If you are right', '+' + n('ka_right'), f'+{n("us_right")} on average'), ('If you are wrong', n('ka_wrong'), f'{n("us_wrong")} on average'),
      ('Worst day', n('ka_worst'), f'{n("us_worst")}, March 16, 2020'), ('Left after one average miss', n('ka_left'), n('us_left')), ('To break even', f'Right {n("ka_need")} of the time', 'Depends on how far the market moves')], 15, .54)
OUTSIDE[-1] += ' 0'
banner(s, 6.15, 'A miss costs far less in our game, and a win pays far less. Small losses still add up.', 17, .65)
note(s, 6.92, src(('Kalshi fee: 0.07 x contracts x price x (1 - price), general markets', 'https://kalshi.com/docs/kalshi-fee-schedule.pdf')) + ['Our figures: past days, 2005 to 2026. Not customer results.'], 11)
# 21
begin('1x 1,000')
s = slide(f'If real money ever opened: about {n("m_keep")} per $1,000 a year', notes='Not in the plan and not a reason to invest today. One case on the whole slide: 1x, no borrowing, moderate fees, worked out for the earlier game, where the balance sat in a pool. It has not been redone for the new game. Every line is in the workbook, Real-money math sheet, column Moderate, block At 1x. The partner share is a guess.', tag=NOT)
table(s, .6, 1.7, [4.0, 5.6, 2.5], [('1x, no borrowing, moderate fees', 'How it is worked out', '$ a year'), ('Fee on money moved', f'{n("a_fee")} each time, {n("a_moves")} changes a week, {n("a_idle")} left in cash', n('m_move')), ('Platform fee', f'{n("a_plat")} of the balance', n('m_plat')), ('Interest on idle cash', f'We keep {n("a_int")}, the player gets the rest', n('m_cash')), ('Instant transfers', f'{n("a_inst")} fee on {n("a_instshare")} of the balance', n('m_inst')),
      ('Lending', 'None at 1x', 'None'), ('The player pays', '', n('m_pays')), ('Loss reserve', f'{n("a_res")} of fees set aside', n('m_res')), ('Partner share', f'{n("a_share")}, a guess. Nobody has agreed', n('m_partner')), ('We keep', '', n('m_keep'))], 14, .445)
banner(s, 6.3, 'Most of it is a fee on each move, which only a licensed broker may be allowed to collect.', 16, .65)
note(s, 7.03, f'Worked out for the earlier game, where money sat in a pool. {ver()}')
# 22
begin('1x 1')
s = slide(f'Real money would need about {n("r_even", "m")} of player money', notes=f'Player money is what players hold in their own accounts. It is not our revenue. The table is every extra yearly cost once real money is open, from the Real-money costs sheet: low, plan and high. Nobody has quoted them. Break-even is the plan total divided by what we keep per dollar, from the slide before. The broker example is a scenario to test. One broker like that would not cover the costs.', tag=NOT)
X = [('Outside compliance program', 'x_comp'), ('Adviser registration and filings', 'x_reg'), ('Legal, ongoing', 'x_legal'), ('Engineer for the broker connection', 'x_eng'), ('Customer support', 'x_sup'), ('Yearly security audit', 'x_sec'), ('Insurance', 'x_ins'), ('Broker platform minimums', 'x_plat'), ('Total', 'x_total')]
table(s, .6, 1.7, [3.7, 1.1, 1.1, 1.1], [('Extra costs a year, our estimates', 'Low', 'Plan', 'High')] + [(a, *(n(f'{k}_{t}', 'k') for t in ('low', 'plan', 'high'))) for a, k in X], 14, .43)
card(s, 7.9, 1.7, 4.8, 4.3, 'ink')
text(s, 8.2, 1.88, 4.25, 4.0, [('Player money that covers it', dict(size=18, bold=True, color='gold', gap=2)), (n('r_even', 'm'), dict(size=28, bold=True, gap=0)), (f'{n("r_even_low", "m")} to {n("r_even_high", "m")} with low or high costs', dict(gap=12)), ('A scenario to test', dict(size=18, bold=True, color='gold', gap=2)), (f'One broker: {n("r_custs")} customers, {n("r_use")} join, {n("r_bal")} each. That is {n("r_broker", "m")} of player money, about {n("r_broker_inc", "k")} a year to us. Not enough alone.', dict(gap=8)), ('No broker has signed and no share has been measured.', dict(bold=True))], 15, 'white')
banner(s, 6.15, 'Not started. It opens only after three paid leagues, one paid partner, a written legal view and a second raise.', 17, .7)
note(s, 6.98, f'Player money belongs to players. It is not our revenue. {ver()}')
# 23
begin('3a-4 30,000')
s = slide('Real money: the legal route we would ask about', notes='This is our research and no attorney has approved it. The money for this work is held back until three leagues and one partner have paid. The free game puts everyone in shared pools on the screen, which would not be allowed with real money. The route here is separate accounts. Rule 3a-4 is a safe harbor for programs that manage many accounts. The SEC looks at pay tied to trades as a sign of being a broker. Forcerank was fined in 2016 for a contest with paid entry and cash prizes.', tag=NOT)
table(s, .6, 1.7, [2.9, 4.8], [('What the law cares about', 'The route we propose'), ('Holding money and trading', 'A licensed broker does both'), ('Choosing investments', 'A registered adviser, ours or the partner\'s'), ('A shared fund', 'None. Each player has their own account'), ('Suitability', 'Checks and limits for each player'), ('Borrowing', 'None at the start'), ('A cut of player profits', 'We do not take one')], 15, .58)
card(s, .6, 5.95, 7.7, .85); text(s, .85, 5.95, 7.2, .85, 'The free game stays separate: no pay-in, no prize and no cash-out.', 16, 'ink', True, MSO_ANCHOR.MIDDLE)
card(s, 8.6, 1.7, 4.1, 5.1, 'ink')
text(s, 8.9, 1.92, 3.55, 4.7, [('Waiting for written answers', dict(size=20, bold=True, color='gold', gap=10)), 'Attorney: the free game and paid leagues.', 'Attorney: this real-money route, separately and later.', "Any university or employer: who owns the work.", 'A data company: the right to show prices.', 'A broker: duties, fees and conditions, later.', ('We have none of these yet. No tester is invited before the first, third and fourth.', dict(bold=True))], 15, 'white', gap=9)
text(s, .6, 6.9, 12.1, .5, [('Sources: SEC Rule 3a-4', dict(url='https://www.law.cornell.edu/cfr/text/17/270.3a-4')), ('SEC guide to broker-dealer registration', dict(url='https://www.sec.gov/reportspubs/investor-publications/divisionsmarketregbdguidehtm.html'))], 11, 'soft', gap=0)
# every number on a slide is ours (from the workbook), from a linked source, or a plain fact listed in begin()
loose = []
for i, sl in enumerate(P.slides):
    words = []
    for sh in sl.shapes:
        if sh.has_text_frame: words.append(sh.text_frame.text)
        if sh.has_table: words += [c.text_frame.text for r_ in sh.table.rows for c in r_.cells]
    allowed = {m for u in used[i] for m in re.findall(NUM, u)} | set(re.findall(NUM, OUTSIDE[i]))
    allowed |= {m for k in ('email', 'class_year', 'weekly_hours', 'experience') for m in re.findall(NUM, WHO.get(k, ''))}
    loose += [f'slide {i + 1}: {m}' for m in re.findall(NUM, ' '.join(words)) if m.rstrip(',') not in allowed]
if loose:
    sys.exit('numbers without a source: ' + '; '.join(loose))
first = {}
for i, ks in enumerate(keys, 1):
    for k in ks: first.setdefault(k, i)
if '--map' in sys.argv:
    print('SLIDES = {' + ',\n          '.join(f"{i}: '{' '.join(k for k in first if first[k] == i)}'" for i in sorted(set(first.values()))) + '}')
else:
    wrong = [f'{k}: slide {i}, workbook says {FIG[k][2]}' for k, i in first.items() if FIG[k][2] != i] + [f'{k}: in the workbook map, on no slide' for k, x in FIG.items() if x[2] != 'Not shown' and k not in first]
    if wrong:
        sys.exit('slide map in investor_model.py is out of date, run with --map: ' + '; '.join(wrong))
for i, sl in enumerate(P.slides, 1): text(sl, 12.3, 7.12, .6, .25, str(i), 11, 'bg' if i in (1, 13) else 'soft')
P.core_properties.title, P.core_properties.author = 'Red or Green seed deck', ''
out = H / ('01_seed_deck_v5.pptx' if (H / '~$01_seed_deck.pptx').exists() else '01_seed_deck.pptx')
P.save(out)
gaps = [k for k, x in WHO.items() if not x]
print(out.name, len(P.slides), 'slides. Every number has a source.', f'Still to fill in company/founder.json: {", ".join(gaps)}' if gaps else '')
