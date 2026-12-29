"""Investor spreadsheet with live formulas. Blue cells are inputs. Run: python build_docs.py --sheet"""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

VERSION = '6 (2026-12-29)'                                     # raise it whenever a number changes; the deck prints it
OUT = Path(__file__).resolve().parent / 'investor/06_investor_model.xlsx'
TEST = json.loads((OUT.parent / 'strict_test.json').read_text())
HOME = json.loads((OUT.parent / 'home_test.json').read_text())                  # the new game, share of simulated players ahead of the market
R10 = json.loads((OUT.parents[2] / 'roles/round10.json').read_text())
DECK = {}                                                              # key: (slide, what it is, cell formula, format, kind)
F = lambda **k: Font(name='Arial', size=10, **k)
BLUE, BOLD, HEAD, LINK = F(color='0000FF'), F(bold=True), PatternFill('solid', fgColor='D9ECEC'), F(color='008000')
USD, USD2, PCT = '$#,##0;($#,##0);"-"', '$#,##0.00', '0.0%'
N, Z = 18, 'S'                                                       # 18 months, last month in column S

INPUTS = [
    ('raise', 'Money raised', 250000, USD, 'The ask'),
    ('cap', 'SAFE post-money cap', 5000000, USD, 'Opening position. A judgement, not a market price'),
    ('league', 'Private league, per 20-day round', 149, USD, 'Test price'),
    ('pro_league', 'Pro Club league, per round', 249, USD, 'Test price. Logo, chat recaps and export are not built yet'),
    ('pro_share', 'Share of leagues that take Pro Club', .25, PCT, 'Guess'),
    ('setup', 'White-label setup', 2500, USD, 'Test price'),
    ('partner', 'White-label price per month', 2000, USD, 'Test price, 3-month minimum. The nearest list price found is StockTrak, branded sites from $500'),
    ('sub', 'Player Pro per month', 4.99, USD2, 'Test price. Never a game advantage'),
    ('ach', 'Bank transfer fee per partner invoice', 5, USD2, 'Assumed'),
    ('card', 'Card fee, percent', .029, PCT, 'Wave price page, read 2026-12-28'),
    ('card_each', 'Card fee, each payment', .60, USD2, 'Wave price page, read 2026-12-28'),
    ('yield', 'Yield on unused cash', .04, PCT, 'Illustrative. 3-month Treasury bills were about 4.3% on 2026-12-24, before fund costs'),
    ('founder', 'Founder pay per month', 4500, USD, 'Nothing is paid before the league gate below is met. Set the hours to match'),
    ('tax', 'Employer payroll tax', .085, PCT, 'Estimate: 7.65% plus unemployment tax. Accountant to confirm'),
    ('dev', 'Contract development per month', 1500, USD, 'The beta is already built'),
    ('growth', 'Sales and growth per month', 1500, USD, 'No paid ads until 30% are active on day 14'),
    ('data', 'Price data per month', 499, USD, 'Upper end. Twelve Data lists $149 to $499 for startups. A Cboe licence for VIX and one-day VIX is not included and has not been quoted'),
    ('wl_data', 'Extra data rights once a partner signs, per month', 800, USD, 'Twelve Data lists US stock white-labeling from $9,600 a year, on its custom plan. Get a quote'),
    ('tools', 'Hosting, email, tools per month', 100, USD, 'Budget file, rounded up'),
    ('insure', 'Insurance per month', 347, USD, 'Insureon averages, June 2026'),
    ('legal', 'Legal and formation, months 1 to 6', 25000, USD, 'Budget to get quotes against'),
    ('rm_legal', 'Real-money legal and broker work, held back', 30000, USD, 'Guess: written opinion, adviser setup, partner contract. Get quotes. Nothing is spent before both gates below are met'),
    ('gate_l', 'Gate: paid leagues before that money is released', 3, '0', 'Decision'),
    ('gate_p', 'Gate: paid partners before that money is released', 1, '0', 'Decision'),
    ('gate_m', 'Months the released money is spread over', 6, '0', 'Decision'),
    ('gate_f', 'Gate: paid leagues before the founder is paid', 3, '0', 'Decision, 2026-12-29. Pay starts the month after'),
    ('security', 'Security review, month 4', 10000, USD, 'Budget to get quotes against'),
    ('sup_partner', 'Support per partner per month', 200, USD, 'Guess, about 4 hours'),
    ('sup_league', 'Support per private league', 25, USD, 'Guess, about half an hour'),
    ('cut_month', 'If sales miss: month the cuts start', 7, '0', 'Decision. Checked at the end of month 6'),
    ('cut_founder', 'If sales miss: cut founder pay by', 0, '0%', 'Not needed: there is no pay before three paid leagues'),
    ('cut_dev', 'If sales miss: cut contract development by', 1, '0%', 'Decision'),
    ('cut_growth', 'If sales miss: cut sales and growth by', .67, '0%', 'Decision'),
    ('share', 'Real money: share of income the partner keeps', .3, '0%', 'Guess. No partner has been asked')]
QUOTE = {'data', 'wl_data', 'insure', 'legal', 'rm_legal', 'security', 'tax'}
LISTED = {'card', 'card_each'}
CHOICE = {'gate_l', 'gate_p', 'gate_m', 'gate_f', 'raise', 'cap', 'founder', 'cut_month', 'cut_founder', 'cut_dev', 'cut_growth'}
R = {k: f'Inputs!$D${i}' for i, (k, *_) in enumerate(INPUTS, 5)}

COSTS = [                                                              # key, name, low, plan, high, source: extra yearly costs once real money is open
    ('x_comp', 'Outside compliance program', 40000, 95000, 150000, 'One provider page gives $40,000 to $150,000 a year. Weak source, get quotes'),
    ('x_reg', 'Adviser registration and filings', 6000, 15000, 15000, '$6,000 to $15,000 a year for one person, valueaddvc.com, July 2026'),
    ('x_legal', 'Legal, ongoing', 30000, 60000, 100000, 'Guess'),
    ('x_eng', 'Engineer for the broker connection', 100000, 130000, 160000, 'Guess, full cost of one hire'),
    ('x_sup', 'Customer support', 45000, 60000, 120000, 'Guess, one hire. Two in the high case'),
    ('x_sec', 'Yearly security audit', 15000, 35000, 70000, 'Published audit fees run from about $8,000 to over $50,000, before preparation'),
    ('x_ins', 'Insurance', 10000, 25000, 50000, 'Guess'),
    ('x_plat', 'Broker platform minimums', 12000, 36000, 100000, 'Guess. Brokers do not publish these prices')]
LEAGUES = [0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 3, 4, 4, 5, 5, 5, 6, 6]
NEW = [0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 1]
LEFT = [0] * 14 + [1, 0, 0, 0]
SUBS = [0, 0, 5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140]
LINKS = [0] * 5 + [500, 500, 500, 750, 750, 1000, 1000, 1000, 1000, 1250, 1250, 1500, 1500]
ROWS = ['New private leagues', 'New white-label partners', 'Partners who leave', 'Partners at month end', 'Player Pro members', 'Broker links and sponsors',
        'League income', 'White-label monthly income', 'White-label setup income', 'Player Pro income', 'Payment fees', 'Income after fees',
        'Founder pay', 'Employer payroll tax', 'Contract development', 'Sales and growth', 'Price data', 'Extra data rights for partners', 'Hosting, email, tools', 'Insurance', 'Support', 'Legal', 'Real-money legal and broker work', 'Security review',
        'Total costs', 'Profit or loss before interest', 'Interest on unused cash', 'Profit or loss', 'Same, without setup fees or interest', 'Cash at month end']
r = {n: i for i, n in enumerate(ROWS, 6)}

SLIDES = {1: 'raise',
          4: 'h_random_free_20 h_random_free_252 h_random_tested_252 h_50_free_20 h_50_free_252 h_50_tested_252 h_55_free_20 h_55_free_252 h_55_tested_252',
          5: 'league lg_left setup partner cv_left version',
          6: 'mk_club mk_sim mk_sim_sh mk_cu mk_cu_sh mk_cu5 y3_mon_n mk_need',
          7: 'pl_in pl_left',
          8: 'u_rm',
          9: 'b_inc1 b_inc2 b_inc3 b_cost1 b_cost2 b_cost3 b_pl1 b_pl2 b_pl3 y3_lg_n b_other3 b_without3',
          10: 'y3_mon_each y3_mon y3_set_n y3_set_each y3_set y3_lg_each y3_lg y3_ot y3_fee y3_inc y3_pre y3_hire y3_pl y3_wo cv_n cv_cost cv_n3 cv_cost3',
          11: 'plan_built plan_inc18 half_inc18 none_inc18 nonecut_inc18 plan_first plan_repeat plan_pl18 half_pl18 none_pl18 nonecut_pl18 plan_cash18 half_cash18 none_cash18 nonecut_cash18 half_lasts none_lasts nonecut_lasts half_lastsx none_lastsx nonecut_lastsx cut_saves plan_builtcash',
          13: 'u_rm1 u_rm2 u_founder u_legal u_dev u_growth u_data u_sec u_keep cap dilution',
          15: 'h_random_old_20 h_random_old_252 h_50_old_20 h_50_old_252 h_55_old_20 h_55_old_252 h_random_tested_20 h_50_tested_20 h_55_tested_20 h_random_fees_off_20 h_random_fees_off_252 h_50_fees_off_20 h_50_fees_off_252 h_55_fees_off_20 h_55_fees_off_252',
          16: 'g_random_typ g_random_low g_random_bad g_random_fall g_50_typ g_50_low g_50_bad g_50_fall g_55_typ g_55_low g_55_bad g_55_fall g_mkt_typ g_mkt_low g_mkt_bad g_mkt_fall us_worst',
          18: 'c_green_right c_green_wrong t_green_year t_green_worst t_green_fall t_green_l252 c_red_right c_red_wrong t_red_year t_red_worst t_red_l252 c_vol_right c_vol_wrong t_vol_year t_vol_worst t_vol_fall t_vol_l252 c_market_right c_market_wrong t_spy_year t_spy_worst t_spy_fall t_spy_l252',
          19: 'p_rand p_spy p_rand_lose p_spy_lose m_keep r_even',
          20: 'ka_contracts ka_fee us_fee_real ka_right us_right ka_wrong us_wrong ka_worst ka_left us_left ka_need',
          21: 'a_fee a_moves a_idle m_move a_plat m_plat a_int m_cash a_inst a_instshare m_inst m_pays a_res m_res a_share m_partner',
          22: 'x_comp_low x_comp_plan x_comp_high x_reg_low x_reg_plan x_reg_high x_legal_low x_legal_plan x_legal_high x_eng_low x_eng_plan x_eng_high x_sup_low x_sup_plan x_sup_high x_sec_low x_sec_plan x_sec_high x_ins_low x_ins_plan x_ins_high x_plat_low x_plat_plan x_plat_high x_total_low x_total_plan x_total_high r_even_low r_even_high r_custs r_use r_bal r_broker r_broker_inc'}


def head(ws, title, note):
    ws['A1'] = title; ws['A1'].font = Font(name='Arial', size=14, bold=True); ws['A2'] = note


def bar(ws, row, *cells):
    for i, x in enumerate(cells, 1):
        c = ws.cell(row, i, x); c.font = BOLD; c.fill = HEAD; c.alignment = Alignment(wrap_text=True, vertical='center')


def month_sheet(wb, name, share, note, cuts=False):
    m = wb.create_sheet(name)
    head(m, name, note)
    m['A4'] = 'Share of the sales guesses that come true'; m['B4'] = share; m['B4'].font = BLUE; m['B4'].number_format = '0%'
    bar(m, 5, 'Month', *range(1, N + 1), 'Months 1 to 12')
    for n, i in r.items(): m.cell(i, 1, n)
    for k in range(N):
        c, p = L(k + 2), L(k + 1); a = lambda n: f'{c}{r[n]}'
        for n, v in (('New private leagues', LEAGUES), ('New white-label partners', NEW), ('Partners who leave', LEFT), ('Player Pro members', SUBS), ('Broker links and sponsors', LINKS)):
            m[a(n)] = f'={v[k]}*$B$4'; m[a(n)].font = BLUE
            m[a(n)].number_format = USD if n.startswith('Broker') else '0.0;-0.0;"-"' if share not in (0, 1) else '0;-0;"-"'
        m[a('Partners at month end')] = f'={"" if k == 0 else p + str(r["Partners at month end"]) + "+"}{a("New white-label partners")}-{a("Partners who leave")}'
        m[a('Partners at month end')].number_format = m[a('New private leagues')].number_format
        m[a('League income')] = f'={a("New private leagues")}*({R["league"]}*(1-{R["pro_share"]})+{R["pro_league"]}*{R["pro_share"]})'
        m[a('White-label monthly income')] = f'={a("Partners at month end")}*{R["partner"]}'
        m[a('White-label setup income')] = f'={a("New white-label partners")}*{R["setup"]}'
        m[a('Player Pro income')] = f'={a("Player Pro members")}*{R["sub"]}'
        m[a('Payment fees')] = f'=-(({a("League income")}+{a("Player Pro income")})*{R["card"]}+({a("New private leagues")}+{a("Player Pro members")})*{R["card_each"]}+{a("Partners at month end")}*{R["ach"]})'
        m[a('Income after fees')] = f'={a("Broker links and sponsors")}+SUM({a("League income")}:{a("Payment fees")})'
        cut = lambda k: f'*(1-IF({c}$5>={R["cut_month"]},{R[k]},0))' if cuts else ''
        for n, x in (('Founder pay', '0' if k == 0 else f'IF(SUM($B{r["New private leagues"]}:{p}{r["New private leagues"]})>={R["gate_f"]},{R["founder"]}{cut("cut_founder")},0)'), ('Employer payroll tax', f'{a("Founder pay")}*{R["tax"]}'), ('Contract development', R['dev'] + cut('cut_dev')), ('Sales and growth', R['growth'] + cut('cut_growth')),
                     ('Support', f'{a("Partners at month end")}*{R["sup_partner"]}+{a("New private leagues")}*{R["sup_league"]}'), ('Price data', R['data']),
                     ('Extra data rights for partners', f'IF({a("Partners at month end")}>0,{R["wl_data"]},0)'), ('Hosting, email, tools', R['tools']), ('Insurance', R['insure']),
                     ('Legal', f'IF({c}$5<=6,{R["legal"]}/6,0)'), ('Real-money legal and broker work', '0' if k == 0 else f'IF(AND(SUM($B{r["New private leagues"]}:{p}{r["New private leagues"]})>={R["gate_l"]},SUM($B{r["New white-label partners"]}:{p}{r["New white-label partners"]})>={R["gate_p"]}' + (f',{c}$5<{R["cut_month"]}' if cuts else '') + f'),MIN({R["rm_legal"]}/{R["gate_m"]},{R["rm_legal"]}-SUM($B{r["Real-money legal and broker work"]}:{p}{r["Real-money legal and broker work"]})),0)'), ('Security review', f'IF({c}$5=4,{R["security"]},0)')): m[a(n)] = '=' + x
        m[a('Total costs')] = f'=SUM({a("Founder pay")}:{a("Security review")})'
        m[a('Profit or loss before interest')] = f'={a("Income after fees")}-{a("Total costs")}'
        before = R['raise'] if k == 0 else f'{p}{r["Cash at month end"]}'
        m[a('Interest on unused cash')] = f'=MAX(0,{before})*{R["yield"]}/12'
        m[a('Profit or loss')] = f'={a("Profit or loss before interest")}+{a("Interest on unused cash")}'
        m[a('Same, without setup fees or interest')] = f'={a("Profit or loss before interest")}-{a("White-label setup income")}'
        m[a('Cash at month end')] = f'={before}+{a("Profit or loss")}'
    t, keep = L(N + 2), ('Partners at month end', 'Player Pro members', 'Cash at month end')
    for n, i in r.items():
        m[f'{t}{i}'] = f'=M{i}' if n in keep else f'=SUM(B{i}:M{i})'
        for k in range(2, N + 3):
            if i >= r['League income']: m.cell(i, k).number_format = USD
        if n in ('Income after fees', 'Total costs', 'Profit or loss', 'Same, without setup fees or interest', 'Cash at month end'):
            for k in range(1, N + 3): m.cell(i, k).font = BOLD
        m[f'{t}{i}'].number_format = m[f'B{i}'].number_format
    pl, rec, cash = (r[n] for n in ('Profit or loss', 'Same, without setup fees or interest', 'Cash at month end'))
    e = r['Cash at month end'] + 2
    first = lambda i: f'=IFERROR(INDEX($B$5:${Z}$5,MATCH(TRUE,INDEX(B{i}:{Z}{i}>0,0),0)),"not in {N} months")'
    m[f'A{e}'], m[f'B{e}'] = 'First month with a profit', first(pl)
    m[f'A{e + 1}'], m[f'B{e + 1}'] = 'First month with a profit from repeat income only', first(rec)
    m[f'A{e + 2}'], m[f'B{e + 2}'] = 'Lowest cash in 18 months', f'=MIN(B{cash}:{Z}{cash})'; m[f'B{e + 2}'].number_format = USD
    m[f'A{e + 3}'] = 'Months the cash lasts'
    m[f'B{e + 3}'] = f'=IF({Z}{cash}<=0,COUNTIF(B{cash}:{Z}{cash},">0"),IF({Z}{rec}>=0,"no end in this plan",{N}+INT({Z}{cash}/-{Z}{rec})))'
    held = f'({R["rm_legal"]}-SUM(B{r["Real-money legal and broker work"]}:{Z}{r["Real-money legal and broker work"]}))'
    m[f'A{e + 4}'] = 'Months the cash lasts if the held-back legal money is never touched'
    m[f'B{e + 4}'] = f'=IF({Z}{cash}-{held}<=0,"under {N}",IF({Z}{rec}>=0,"no end in this plan",{N}+INT(({Z}{cash}-{held})/-{Z}{rec})))'
    b = e + 6                                                          # the same months with only what is built today
    m[f'A{b}'], m[f'A{b + 1}'] = 'Repeat result without Player Pro and sponsors, not built', 'Cash without them, about'
    for k in range(N):
        c = L(k + 2); other = f'({c}{r["Player Pro income"]}+{c}{r["Broker links and sponsors"]}-{c}{r["Player Pro income"]}*{R["card"]}-{c}{r["Player Pro members"]}*{R["card_each"]})'
        m[f'{c}{b}'] = f'={c}{rec}-{other}'
        m[f'{c}{b + 1}'] = f'={c}{cash}-SUM($B{r["Player Pro income"]}:{c}{r["Player Pro income"]})*(1-{R["card"]})-SUM($B{r["Broker links and sponsors"]}:{c}{r["Broker links and sponsors"]})+SUM($B{r["Player Pro members"]}:{c}{r["Player Pro members"]})*{R["card_each"]}'
        for q in (b, b + 1): m[f'{c}{q}'].number_format = USD
    m[f'A{b + 2}'], m[f'B{b + 2}'] = 'First month with a profit from repeat income only, without them', first(b)
    for k in range(5):
        for c in 'AB': m[f'{c}{e + k}'].font = BOLD
        m[f'B{e + k}'].alignment = Alignment(horizontal='right')
    m.freeze_panes = 'B6'
    return m, e


def main():
    wb = Workbook(); a = wb.active; a.title = 'Inputs'
    head(a, 'Red or Green: investor model', f'For investors. Model version {VERSION}. The deck prints the same version. No customer has paid yet, so every price and sales number is a guess to test. Type a real number in the yellow column and it replaces the guess everywhere.')
    bar(a, 4, 'Input', 'Plan', 'Actual or quote', 'Used', 'What it is today', 'Where it comes from')
    for i, (k, n, v, f, src) in enumerate(INPUTS, 5):
        a.cell(i, 1, n); c = a.cell(i, 2, v); c.font = BLUE; c.number_format = f
        c = a.cell(i, 3); c.fill = PatternFill('solid', fgColor='FFFF99'); c.number_format = f
        c = a.cell(i, 4, f'=IF(ISBLANK(C{i}),B{i},C{i})'); c.number_format = f; c.font = BOLD
        a.cell(i, 5, 'Our decision' if k in CHOICE else 'Published price' if k in LISTED else 'Estimate, quote needed' if k in QUOTE else 'Guess, nobody has paid' if 'Test price' in src else 'Guess'); a.cell(i, 6, src)
    S = [month_sheet(wb, *x) for x in (('Plan', 1., 'Every sales guess comes true. Leagues and partners only, no real-money income. This is the target, not a forecast.'),
                                       ('Half the sales', .5, 'Half as many customers, same prices and costs. Partners are averages, so they can be fractions.'),
                                       ('Half, with cuts', .5, 'Half as many customers. The spending cuts on the Inputs sheet start in month 7. Assumes the cuts do not lower sales, which is hopeful: less growth money could mean fewer customers.', True),
                                       ('No sales', 0., 'Nobody pays and nothing is cut. Shows how long the money lasts.'),
                                       ('No sales, with cuts', 0., 'Nobody pays. The spending cuts on the Inputs sheet start in month 7.', True))]
    x = wb.create_sheet('Side by side', 1)
    head(x, 'The same 18 months, five ways', 'Leagues and partners only. Real money is not in any of these.')
    bar(x, 4, 'Result', *(m.title for m, _ in S))
    LINES = [('First month with a profit', 0, '0'), ('First month with a profit from repeat income only', 1, '0'), ('Lowest cash in 18 months', 2, USD), ('Months the cash lasts', 3, '0')]
    for j, (n, off, f) in enumerate(LINES, 5):
        x.cell(j, 1, n)
        for k, (m, e) in enumerate(S, 2):
            c = x.cell(j, k, f"='{m.title}'!B{e + off}"); c.font = LINK; c.number_format = f; c.alignment = Alignment(horizontal='right', wrap_text=True)
    for j, (n, row, whole) in enumerate((('Income after fees, 18 months', 'Income after fees', True), ('Costs, 18 months', 'Total costs', True), ('Profit or loss in month 18', 'Profit or loss', False), ('Cash at the end of month 18', 'Cash at month end', False)), 9):
        x.cell(j, 1, n)
        for k, (m, e) in enumerate(S, 2):
            c = x.cell(j, k, f"=SUM('{m.title}'!B{r[row]}:{Z}{r[row]})" if whole else f"='{m.title}'!{Z}{r[row]}"); c.font = LINK; c.number_format = USD
    x.cell(13, 1, 'Months the cash lasts if the held-back legal money is never touched')
    for k, (m, e) in enumerate(S, 2): c = x.cell(13, k, f"='{m.title}'!B{e + 4}"); c.font = LINK; c.alignment = Alignment(horizontal='right', wrap_text=True)
    for k in ('plan', 'half', 'halfcut', 'none', 'nonecut'):
        col = L(('plan', 'half', 'halfcut', 'none', 'nonecut').index(k) + 2)
        for key, row, f in (('first', 5, '0'), ('repeat', 6, '0'), ('low', 7, USD), ('lasts', 8, '0'), ('lastsx', 13, '0'), ('inc18', 9, USD), ('pl18', 11, USD), ('cash18', 12, USD)):
            DECK[f'{k}_{key}'] = (9, f'{x[col + "4"].value}: {x.cell(row, 1).value}', f"='Side by side'!{col}{row}", f, 'Model')
    pe = S[0][1] + 6
    DECK['plan_built'] = (9, 'Plan: first repeat profit without Player Pro and sponsors', f'=Plan!B{pe + 2}', '0', 'Model'); DECK['plan_builtcash'] = (9, 'Plan: cash after month 18 without them, about', f'=Plan!{Z}{pe + 1}', USD, 'Model')
    x['A14'] = 'White-label partners needed to cover monthly costs, after month 6'; x['A14'].font = BOLD
    run = f'({R["founder"]}*(1+{R["tax"]})+{R["dev"]}+{R["growth"]}+{R["data"]}+{R["wl_data"]}+{R["tools"]}+{R["insure"]})'
    x['B14'] = f'=ROUNDUP({run}/({R["partner"]}-{R["ach"]}-{R["sup_partner"]}),0)'; x['B14'].font = BOLD
    DECK['cover'] = (8, 'Partners that cover monthly costs', "='Side by side'!B14", '0', 'Model')
    x['A15'] = 'The same in year 3, after one hire and a normal founder salary'; x['A15'].font = BOLD
    x['B15'] = f"=ROUNDUP(({run}+'Three years, base'!D10/12)/({R['partner']}-{R['ach']}-{R['sup_partner']}),0)"; x['B15'].font = BOLD
    DECK['cover3'] = (8, 'Partners that cover monthly costs in year 3', "='Side by side'!B15", '0', 'Model')
    bar(x, 16, 'What we cut if sales miss', 'Decided now', 'Saves a month')
    for j, (n, k, base) in enumerate((('Founder pay and its tax', 'cut_founder', f'{R["founder"]}*(1+{R["tax"]})'), ('Contract development', 'cut_dev', R['dev']), ('Sales and growth', 'cut_growth', R['growth'])), 17):
        x.cell(j, 1, n); c = x.cell(j, 2, f'={R[k]}'); c.number_format = '0%'; c = x.cell(j, 3, f'={R[k]}*{base}'); c.number_format = USD
    x['A20'] = 'Total'; x['C20'] = '=SUM(C17:C19)'; x['C20'].number_format = USD; x['A20'].font = x['C20'].font = BOLD
    x['A21'] = 'Real-money legal work is not part of the cuts, because it has not been released: it waits for three paid leagues and one paid partner. Trigger for the cuts: fewer than three paid leagues by the end of month 6.'
    DECK['cut_saves'] = (9, 'Cuts save a month', "='Side by side'!C20", USD, 'Model')

    u = wb.create_sheet('Use of funds')
    head(u, 'Where the money goes in year 1', 'From the Plan sheet, months 1 to 12, before any income. Estimates until quotes arrive.')
    bar(u, 4, 'Use', 'Amount', 'What it must produce', 'State')
    for j, (key, n, rows_, want, state) in enumerate((('u_founder', 'Founder and payroll tax', ('Founder pay', 'Employer payroll tax'), 'Starts only after three paid leagues', 'Our decision'),
                                      ('u_legal', 'Legal and formation', ('Legal',), 'Clear ownership, approved terms, answers on paid leagues', 'Estimate, quote needed'),
                                      ('u_dev', 'Development', ('Contract development',), 'Fixes from the beta, then what a paying partner asks for', 'Our decision'),
                                      ('u_growth', 'Sales and growth', ('Sales and growth',), 'A second test group of 100 or more adults', 'Our decision'),
                                      ('u_data', 'Data, hosting, insurance, support', ('Price data', 'Extra data rights for partners', 'Hosting, email, tools', 'Insurance', 'Support'), 'A licence to show prices in the game', 'Data and insurance need quotes'),
                                      ('u_sec', 'Security review', ('Security review',), 'An outside report before public launch', 'Estimate, quote needed'),
                                      ('u_rm', 'Held back: real-money legal work', None, 'Released only after three paid leagues and one paid partner', 'Estimate, quote needed')), 5):
        u.cell(j, 1, n); u.cell(j, 2, f'={R["rm_legal"]}' if rows_ is None else '=' + '+'.join(f'SUM(Plan!B{r[q]}:M{r[q]})' for q in rows_)).number_format = USD; u.cell(j, 3, want); u.cell(j, 4, state)
        DECK[key] = (16, n, f"='Use of funds'!B{j}", USD, 'Model')
    u['A12'], u['B12'], u['C12'] = 'Kept for year 2', f'={R["raise"]}-SUM(B5:B11)', 'Time to finish what year 1 proves'; u['B12'].number_format = USD
    u['A13'], u['B13'] = 'Total raised', '=SUM(B5:B12)'; u['B13'].number_format = USD; u['A13'].font = u['B13'].font = BOLD
    rq = r['Real-money legal and broker work']
    for j, (n, f) in enumerate((('Of the held-back money: spent in year 1 if the plan comes true', f'=SUM(Plan!B{rq}:M{rq})'), ('Of the held-back money: still unspent at the end of year 1', '=B11-B15'), ('If the gates are never met, the whole amount stays unspent', '=B11')), 15):
        u.cell(j, 1, n); u.cell(j, 2, f).number_format = USD
    u['C15'], u['C16'] = 'Plan months 9 to 12: the first partner signs in month 8', 'Carried into year 2 on the sheet Three years, base'
    DECK['u_rm1'] = (16, 'Held-back money spent in year 1 in the plan', "='Use of funds'!B15", USD, 'Model'); DECK['u_rm2'] = (16, 'Held-back money carried into year 2', "='Use of funds'!B16", USD, 'Model')
    DECK['u_keep'] = (16, 'Kept for year 2', "='Use of funds'!B12", USD, 'Model')

    s = wb.create_sheet('What it takes')
    head(s, 'Yearly income by partners and price', 'White label only, setup fees left out. Shows what must be true to matter to an investor.')
    bar(s, 4, 'Partners', *['Price a month'] * 4)
    for j, v in enumerate((500, 1000, 2000, 4000), 2): c = s.cell(5, j, v); c.font = BLUE; c.number_format = USD
    for i, v in enumerate((5, 10, 25, 50, 100, 200), 6):
        s.cell(i, 1, v).font = BLUE
        for j in range(2, 6): c = s.cell(i, j, f'=$A{i}*{L(j)}$5*12'); c.number_format = USD
    s['A13'] = 'Partners needed for $1 million a year'
    for j in range(2, 6): c = s.cell(13, j, f'=ROUNDUP(1000000/({L(j)}5*12),0)'); c.font = BOLD

    x = wb.create_sheet('Real-money math')
    head(x, 'What real money could earn per $1,000', 'Not allowed yet. Every fee here needs an attorney and a licensed partner first. The deck uses one case only: 1x, moderate.')
    bar(x, 4, 'Per $1,000 of player balance, a year', 'Today\'s game', 'Moderate', 'Higher', 'Note')
    I = [('Fee on money moved', (.0005, .0008, .001), '0.00%', ''), ('Borrowing charge per day', (.0004, .00045, .00045), '0.000%', '0.045% is 11.3% a year'),
         ('What lending costs us per year', (.055, .055, .055), PCT, 'Assumed'), ('Pool changes a week', (1.2, 1.2, 1.2), '0.0', 'Beta gate. Replace with the real number'),
         ('Share of the balance left in cash', (.25, .25, .25), PCT, 'Guess. Cash earns no pool fees and no borrowing'), ('Part of the cash interest we keep', (0, .0125, .015), '0.00%', 'Player gets the rest of an illustrative 4%'),
         ('Yearly platform fee', (0, .005, .0075), '0.00%', 'On the whole balance'), ('Instant transfers, fee', (0, .01, .01), PCT, 'Normal transfers free'),
         ('Instant transfers, share of balance a year', (0, .25, .30), PCT, 'Guess'), ('Part of fees kept in a loss reserve', (0, .05, .10), PCT, 'Not income'), ('Extra costs a year, year 3', ("='Real-money costs'!C14",) * 3, USD, 'Real-money costs sheet, Plan column')]
    for i, (n, v, f, note) in enumerate(I, 5):
        x.cell(i, 1, n); x.cell(i, 5, note)
        for j, y in enumerate(v, 2): c = x.cell(i, j, y); c.font = BLUE; c.number_format = f
    k, BLOCK = 17, {}
    for lev in (1, 1.5, 2):
        bar(x, k, f'At {lev}x', "Today's game", 'Moderate', 'Higher', 'How')
        T = [('Fees on money moved', '=1000*(1-{c}9)*{c}5*%g*(1+{c}8*251/5)' % lev), ('Lending', '=1000*(1-{c}9)*%g*({c}6*252-{c}7)' % (lev - 1)), ('Cash interest kept', '=1000*{c}9*{c}10'),
             ('Platform fee', '=1000*{c}11'), ('Instant transfers', '=1000*{c}12*{c}13'), ('Less the reserve', '=-SUM({c}%d:{c}%d)*{c}14' % (k + 1, k + 5)), ('Income per $1,000', '=SUM({c}%d:{c}%d)' % (k + 1, k + 6)),
             ('Player money that covers the extra costs', '={c}15/{c}%d*1000' % (k + 11)), ('What the player pays per $1,000 a year', '=SUM({c}%d:{c}%d)-{c}%d+1000*(1-{c}9)*%g*{c}6*252' % (k + 1, k + 5, k + 2, lev - 1)),
             ('Less the partner share', '=-{c}%d*%s' % (k + 7, R['share'])), ('We keep per $1,000', '={c}%d+{c}%d' % (k + 7, k + 10)), ('Player money for $1 million a year to us', '=1000000/{c}%d*1000' % (k + 11))]
        BLOCK[lev] = k
        for i, (n, f) in enumerate(T, k + 1):
            x.cell(i, 1, n)
            for j in (2, 3, 4): c = x.cell(i, j, f.format(c=L(j))); c.number_format = USD if n.startswith('Player money') else '$#,##0.00;($#,##0.00);"-"'; c.font = BOLD if n in ('Income per $1,000', 'We keep per $1,000') else F()
        k += 14
    for i, t in enumerate(('The roadmap added cash interest on 40% to 50% of balances and also charged pool fees on 100% of them. One dollar cannot be in cash and in a pool, so its totals ($1.93 to $2.46 million at 1x) are too low.',
                           'Interest on cash held inside Red and Big move is left out. Those pools already pay it to players in their daily result, so keeping it would lower their returns.',
                           'Balances are treated as flat. In tests most random players ended a year below where they started, so real income would be lower unless new money comes in.',
                           'A share of player profits is left out on purpose. Advisers generally cannot charge it to ordinary clients.'), k + 1): x.cell(i, 1, t)

    one = BLOCK[1]; mm = "='Real-money math'!C"
    for key, off, n in (('m_move', 1, 'Fee on money moved'), ('m_lend', 2, 'Lending'), ('m_cash', 3, 'Interest on idle cash'), ('m_plat', 4, 'Platform fee'), ('m_inst', 5, 'Instant transfers'), ('m_res', 6, 'Loss reserve'), ('m_gross', 7, 'Income before the partner'),
                        ('m_pays', 9, 'What the player pays'), ('m_partner', 10, 'Partner share'), ('m_keep', 11, 'What we keep')):
        DECK[key] = (10, n + ', per $1,000 a year, 1x, moderate', f'{mm}{one + off}', USD2, 'Model')
    DECK['m_million'] = (11, 'Player money for $1 million a year to us, 1x, moderate', f'{mm}{one + 12}', USD, 'Model')
    for key, row, n, f in (('a_fee', 5, 'Fee on money moved', '0.00%'), ('a_moves', 8, 'Pool changes a week', '0.0'), ('a_idle', 9, 'Share left in cash', '0%'), ('a_int', 10, 'Cash interest we keep', '0.00%'), ('a_plat', 11, 'Platform fee', '0.00%'), ('a_inst', 12, 'Instant transfer fee', '0%'), ('a_instshare', 13, 'Share of balance moved instantly', '0%'), ('a_res', 14, 'Loss reserve', '0%')):
        DECK[key] = (10, n + ', moderate', f'{mm}{row}', f, 'Assumption')
    DECK['a_share'] = (10, 'Partner keeps', f'={R["share"]}', '0%', 'Assumption')

    z = wb.create_sheet('Three years, base', 2)
    head(z, 'Three years of leagues and partners, no real money', 'Targets, not forecasts. Year 1 is the Plan sheet. Years 2 and 3 are guesses until real sales replace them.')
    bar(z, 4, 'Assumption', 'Year 1', 'Year 2', 'Year 3', 'Where it comes from')
    G = [('White-label partners, average', (None, 5, 11), '0', 'Guess'), ('New white-label partners', (None, 7, 7), '0', 'Guess. Plan has 4 in the first half of year 2'), ('Private leagues', (None, 60, 100), '0', 'Guess. Plan has 31 in the first half of year 2'),
         ('Player Pro members, average', (None, 150, 300), '0', 'Guess'), ('Sponsors, a year', (None, 15000, 24000), USD, 'Guess'), ('More staff and founder pay', (None, 0, 150000), USD, 'Guess. One hire and a normal founder salary in year 3')]
    for i, (n, v_, f, note) in enumerate(G, 5):
        z.cell(i, 1, n); z.cell(i, 5, note)
        for j in (3, 4): c = z.cell(i, j, v_[j - 2]); c.number_format = f; c.font = BLUE
    z['A11'], z['E11'] = 'Real-money legal work, released by the gate', 'Whatever year 1 did not spend, once three leagues and one partner have paid'
    z['B11'] = f'=SUM(Plan!B{r["Real-money legal and broker work"]}:M{r["Real-money legal and broker work"]})'
    lg, pt = f'SUM(Plan!B{r["New private leagues"]}:M{r["New private leagues"]})', f'SUM(Plan!B{r["New white-label partners"]}:M{r["New white-label partners"]})'
    z['C11'] = f'=IF(AND({lg}+C7>={R["gate_l"]},{pt}+C6>={R["gate_p"]}),{R["rm_legal"]}-B11,0)'
    z['D11'] = f'=IF(AND({lg}+C7+D7>={R["gate_l"]},{pt}+C6+D6>={R["gate_p"]}),{R["rm_legal"]}-B11-C11,0)'
    for c in 'BCD': z[c + '11'].number_format = USD
    bar(z, 12, 'Result', 'Year 1', 'Year 2', 'Year 3', 'How')
    for i, n in enumerate(('White-label income', 'League income', 'Player Pro and sponsors', 'Payment fees', 'Income after fees', 'Costs', 'Profit or loss', 'Cash at year end'), 13): z.cell(i, 1, n)
    P1 = lambda *n: '=' + '+'.join(f'SUM(Plan!B{r[q]}:M{r[q]})' for q in n)
    z['B13'], z['B14'], z['B15'], z['B16'], z['B18'] = P1('White-label monthly income', 'White-label setup income'), P1('League income'), P1('Player Pro income', 'Broker links and sponsors'), P1('Payment fees'), P1('Total costs')
    for c in ('C', 'D'):
        z[c + '13'] = f'={c}5*{R["partner"]}*12+{c}6*{R["setup"]}'
        z[c + '14'] = f'={c}7*({R["league"]}*(1-{R["pro_share"]})+{R["pro_league"]}*{R["pro_share"]})'
        z[c + '15'] = f'={c}8*{R["sub"]}*12+{c}9'
        z[c + '16'] = f'=-(({c}14+{c}8*{R["sub"]}*12)*{R["card"]}+({c}7+{c}8*12)*{R["card_each"]}+{c}5*12*{R["ach"]})'
        z[c + '18'] = f'={run}*12+{c}5*12*{R["sup_partner"]}+{c}7*{R["sup_league"]}+{c}10+{c}11'
    for c, q in (('B', None), ('C', 'B'), ('D', 'C')):
        z[c + '17'] = f'=SUM({c}13:{c}16)'; z[c + '19'] = f'={c}17-{c}18'; z[c + '20'] = f'={R["raise"] if q is None else q + "20"}+{c}19'
        for i in range(13, 21): z[f'{c}{i}'].number_format = USD
        for i in (17, 19): z[f'{c}{i}'].font = BOLD
    z['E18'], z['E20'] = 'Running costs, support, staff and released legal work', 'No interest and no second raise'
    for j, c in enumerate('BCD', 1):
        for key, row, n in (('b_inc', 17, 'income'), ('b_cost', 18, 'costs'), ('b_pl', 19, 'profit or loss'), ('b_cash', 20, 'cash at year end')):
            DECK[f'{key}{j}'] = (8, f'Base plan, year {j} {n}', f"='Three years, base'!{c}{row}", USD, 'Model')
    z['A22'], z['D22'] = 'Year 3 profit or loss without Player Pro and sponsors, which are not built', f'=D19-D15+D8*{R["sub"]}*12*{R["card"]}+D8*12*{R["card_each"]}'; z['D22'].number_format = USD; z['A22'].font = z['D22'].font = BOLD
    for key, cell, n in (('b_wl3', 'D13', 'White-label income, year 3'), ('b_lg3', 'D14', 'League income, year 3'), ('b_other3', 'D15', 'Player Pro and sponsors, year 3, not built'), ('b_without3', 'D22', 'Year 3 result without Player Pro and sponsors')):
        DECK[key] = (8, n, f"='Three years, base'!{cell}", USD, 'Model')
    DECK['b_partners'] = (8, 'Partners in year 3, average', "='Three years, base'!D5", '0', 'Assumption')

    b_ = wb.create_sheet('How year 3 adds up', 3)
    head(b_, 'How year 3 adds up', 'Every line is linked to the sheet Three years, base. Targets, not forecasts.')
    bar(b_, 4, 'Line', 'How many', 'Each, a year', 'Amount', 'State')
    T3 = "'Three years, base'!"
    for i, (key, n_, many, each, amt, state) in enumerate((('y3_mon', 'Partners, monthly price', f'={T3}D5', f'={R["partner"]}*12', '=B5*C5', 'None signed'), ('y3_set', 'New partners, setup', f'={T3}D6', f'={R["setup"]}', '=B6*C6', 'None signed'),
                                                           ('y3_wl', 'Partner income', None, None, '=D5+D6', ''), ('y3_lg', 'Private leagues', f'={T3}D7', f'={T3}D14/{T3}D7', '=B8*C8', 'None sold. The average mixes the two league prices'),
                                                           ('y3_ot', 'Player Pro and sponsors', None, None, f'={T3}D15', 'Not built'), ('y3_fee', 'Card and transfer fees', None, None, f'={T3}D16', ''), ('y3_inc', 'Income after fees', None, None, '=SUM(D7:D10)', ''),
                                                           ('y3_run', 'Running costs', None, None, f'=-{run}*12', 'Founder, contractor, growth, data, tools, insurance'), ('y3_sup', 'Support for partners and leagues', None, None, f'=-({T3}D5*12*{R["sup_partner"]}+{T3}D7*{R["sup_league"]})', ''),
                                                           ('y3_pre', 'Costs before the year 3 hire', None, None, f'=D12+D13-{T3}D11', ''), ('y3_hire', 'Year 3 hire and founder pay rise', None, None, f'=-{T3}D10', 'Guess'), ('y3_cost', 'Total costs', None, None, '=D14+D15', ''),
                                                           ('y3_pl', 'Profit', None, None, '=D11+D16', ''), ('y3_wo', 'Profit without Player Pro and sponsors', None, None, f'={T3}D22', '')), 5):
        b_.cell(i, 1, n_); b_.cell(i, 5, state)
        if many: b_.cell(i, 2, many).number_format = '0'; b_.cell(i, 3, each).number_format = USD; DECK[key + '_n'] = (8, n_ + ', number', f"='How year 3 adds up'!B{i}", '0', 'Assumption'); DECK[key + '_each'] = (8, n_ + ', each', f"='How year 3 adds up'!C{i}", USD, 'Test price')
        c = b_.cell(i, 4, amt); c.number_format = USD; DECK[key] = (8, n_ + ', year 3', f"='How year 3 adds up'!D{i}", USD, 'Model')
        if key in ('y3_wl', 'y3_inc', 'y3_cost', 'y3_pl'): b_.cell(i, 1).font = c.font = BOLD
    b_['A20'], b_['D20'] = 'Check: difference from the sheet Three years, base. Must be 0', f'=ROUND(D17-{T3}D19,2)'
    bar(b_, 22, 'How many partners cover the costs of a month', 'Before the hire', 'After the hire')
    for i, (key, n_, x1, x2) in enumerate((('cv_cost', 'Costs a month before partner support', f'={run}', f'={run}+{T3}D10/12'), ('cv_left', 'What one partner leaves after support and transfer fee', f'={R["partner"]}-{R["ach"]}-{R["sup_partner"]}', '=B24'), ('cv_n', 'Partners needed', '=ROUNDUP(B23/B24,0)', '=ROUNDUP(C23/C24,0)')), 23):
        b_.cell(i, 1, n_)
        for j, (tag, x_) in enumerate((('', x1), ('3', x2)), 2): c = b_.cell(i, j, x_); c.number_format = '0' if key == 'cv_n' else USD; DECK[key + tag] = (8, n_ + (', after the hire' if tag else ', before the hire'), f"='How year 3 adds up'!{L(j)}{i}", c.number_format, 'Model')
    b_['A27'], b_['B27'], b_['C27'] = 'What one $149 league leaves after card fee and support', f'={R["league"]}*(1-{R["card"]})-{R["card_each"]}-{R["sup_league"]}', 'Before price data and other fixed costs'; b_['B27'].number_format = USD; DECK['lg_left'] = (8, 'What one league leaves after card fee and support', "='How year 3 adds up'!B27", USD, 'Model')
    bar(b_, 28, 'One partner pilot, three months', 'Amount', 'How')
    for i, (key, n_, f, how) in enumerate((('pl_in', 'The partner pays', f'={R["setup"]}+3*{R["partner"]}', 'Setup plus three months'), ('pl_data', 'Extra data rights', f'=-3*{R["wl_data"]}', 'List price, quote needed'), ('pl_sup', 'Support and transfer fees', f'=-3*({R["sup_partner"]}+{R["ach"]})', 'Guess'), ('pl_left', 'Left for the company', '=SUM(B29:B31)', 'Before founder time to win and set up the partner')), 29):
        b_.cell(i, 1, n_); b_.cell(i, 3, how); c = b_.cell(i, 2, f); c.number_format = USD; DECK[key] = (8, 'Partner pilot: ' + n_, f"='How year 3 adds up'!B{i}", USD, 'Model')

    k_ = wb.create_sheet('Market arithmetic')
    head(k_, 'What each group of buyers could pay', 'Arithmetic, not a forecast. Counts and other companies\' prices come from the linked pages, read 2026-12-29. Nobody in any group has been asked yet.')
    bar(k_, 4, 'Group', 'How many there are', 'Share that buys', 'Pays a year', 'Result a year', 'Where it comes from')
    for i, (key, n_, cnt, sh, pays, src) in enumerate((('mk_club', 'Four-year colleges, one club, two leagues a year', 2637, 1, f'=2*{R["league"]}', 'nces.ed.gov, 2020-21. Our test price. Every college is a ceiling, not a target'),
                                                       ('mk_sim', 'The same colleges at the smallest StockTrak site licence', 2637, .1, 5000, 'stocktrak.com, $5,000 a year for up to 300 accounts. We do not sell a course tool today'),
                                                       ('mk_cu', 'US credit unions above $500 million in assets, our price', 751, .1, f'={R["partner"]}*12', 'ncua.gov, 2026 Q3. 751 of 4,186'),
                                                       ('mk_cu5', 'The same at the lowest list price we found', 751, .1, '=500*12', 'stocktrak.com, branded sites start at $500 a month')), 5):
        for j, (v_, nf) in enumerate(((n_, '@'), (cnt, '#,##0'), (sh, '0%'), (pays, USD), (f'=B{i}*C{i}*D{i}', USD), (src, '@')), 1): c = k_.cell(i, j, v_); c.number_format = nf
        DECK[key] = (10, n_, f"='Market arithmetic'!E{i}", USD, 'Arithmetic'); DECK[key + '_sh'] = (10, n_ + ', share', f"='Market arithmetic'!C{i}", '0%', 'Assumption')
    k_['A10'], k_['E10'] = 'Our year 3 partners as a share of the 751 larger credit unions', f"='Three years, base'!D5/B7"; k_['E10'].number_format = PCT; DECK['mk_need'] = (10, 'Year 3 partners as a share of larger credit unions', "='Market arithmetic'!E10", PCT, 'Arithmetic')

    y = wb.create_sheet('Real money, upside', 4)
    head(y, 'Upside only: what real money could add', 'NOT in the base plan. Needs a written legal path, a signed partner, real fill costs and a second raise. Real money opens halfway through year 2 at the earliest.')
    bar(y, 4, 'Assumption', 'Year 1', 'Year 2', 'Year 3', 'Where it comes from')
    for i, (n, v_, f, note) in enumerate((('Player money at year end', (0, 5000000, 20000000), USD, "Early targets. No evidence yet"), ('Part of the year real money is open', (0, .5, 1), '0%', 'Halfway through year 2'),
                                          ('Total costs with real money', (None, "='Three years, base'!C18+C6*'Real-money costs'!C14", "='Three years, base'!D18+'Real-money costs'!C14"), USD, 'Base costs plus the Real-money costs sheet. Half of it in year 2'), ('Average balance of a player', (2500, 2500, 2500), USD, 'Guess')), 5):
        y.cell(i, 1, n); y.cell(i, 5, note)
        for j in (2, 3, 4):
            if v_[j - 2] is not None: c = y.cell(i, j, v_[j - 2]); c.number_format = f; c.font = BLUE
    y['B7'] = "='Three years, base'!B18"; y['B7'].font = LINK; y['B7'].number_format = USD
    bar(y, 10, 'Result, 1x and moderate fees', 'Year 1', 'Year 2', 'Year 3', 'How')
    for i, n in enumerate(('Average player money', 'We keep per $1,000', 'Real-money income we keep', 'Income from leagues and partners', 'Total income', 'Extra costs real money brings', 'Profit or loss with real money', 'Profit or loss without it', 'Cash at year end without another raise', 'Players needed at year end'), 11): y.cell(i, 1, n)
    for j, c in enumerate('BCD'):
        q = 'ABC'[j]
        y[c + '11'] = f'=({"0" if j == 0 else q + "5"}+{c}5)/2*{c}6'; y[c + '12'] = f"='Real-money math'!$C${one + 11}"; y[c + '13'] = f'={c}11/1000*{c}12'
        y[c + '14'] = f"='Three years, base'!{c}17"; y[c + '15'] = f'={c}13+{c}14'; y[c + '16'] = f"={c}7-'Three years, base'!{c}18"; y[c + '17'] = f'={c}15-{c}7'
        y[c + '18'] = f"='Three years, base'!{c}19"; y[c + '19'] = f'={R["raise"] if j == 0 else q + "19"}+{c}17'; y[c + '20'] = f'={c}5/{c}8'
        for i in range(11, 21): y[f'{c}{i}'].number_format = '#,##0;-#,##0;"-"' if i == 20 else USD2 if i == 12 else USD
        for i in (15, 17): y[f'{c}{i}'].font = BOLD
    y['E11'], y['E19'] = 'Straight line from start to end balance, times the part of the year open', 'Below zero means a second raise is needed first'
    for col, key, src in (('C', 'r_even_low', 'B'), ('D', 'r_even_high', 'D')):
        y[f'{col}22'] = f"='Real-money costs'!{src}14/D12*1000"; y[f'{col}22'].number_format = USD
        DECK[key] = (11, 'The same with ' + ('low' if src == 'B' else 'high') + ' costs', f"='Real money, upside'!{col}22", USD, 'Model')
    y['E22'] = 'Plan, then with low and with high costs'
    y['A22'], y['B22'] = 'Average player money that pays for the extra costs of year 3', '=D16/D12*1000'; y['B22'].number_format = USD; y['A22'].font = y['B22'].font = BOLD
    bar(y, 24, 'How income grows with player money', 'Player money', 'Income to us a year', 'Players at the average balance')
    for i, m_ in enumerate((20e6, 50e6, 100e6, 250e6, 500e6), 25):
        c = y.cell(i, 2, m_); c.font = BLUE; c.number_format = USD; y.cell(i, 3, f'=B{i}/1000*$D$12').number_format = USD; y.cell(i, 4, f'=B{i}/$D$8').number_format = '#,##0'
        DECK[f's_money{i - 24}'] = (11, f'Player money, step {i - 24}', f"='Real money, upside'!B{i}", USD, 'Assumption'); DECK[f's_inc{i - 24}'] = (11, f'Income at step {i - 24}', f"='Real money, upside'!C{i}", USD, 'Model')
        DECK[f's_players{i - 24}'] = (11, f'Players at step {i - 24}', f"='Real money, upside'!D{i}", '#,##0', 'Model')
    bar(y, 31, 'One way to reach the larger steps', 'Number', 'Where it comes from')
    for i, (n, v_, f, note) in enumerate((('Customers of one broker partner', 500000, '#,##0', 'Guess, a mid-size broker'), ('Share who use the game with real money', .02, '0%', 'Guess, to be measured'), ('Average balance', 1000, USD, 'Guess, lower than above because they did not come for us')), 32):
        y.cell(i, 1, n); c = y.cell(i, 2, v_); c.number_format = f; c.font = BLUE; y.cell(i, 3, note)
    y['A35'], y['B35'] = 'Player money from one broker', '=B32*B33*B34'; y['A36'], y['B36'] = 'Brokers of that size for $250 million', '=ROUNDUP(B28/B35,0)'; y['B35'].number_format = USD
    y['A37'], y['B37'] = 'Income to us from one such broker, a year', '=B35/1000*$D$12'; y['B37'].number_format = USD
    for key, cell, n, f, kind in (('r_inc2', 'C13', 'Real-money income, year 2', USD, 'Model'), ('r_inc3', 'D13', 'Real-money income, year 3', USD, 'Model'), ('r_tot3', 'D15', 'Total income with real money, year 3', USD, 'Model'), ('r_pl3', 'D17', 'Profit or loss with real money, year 3', USD, 'Model'),
                                  ('r_cost3', 'D7', 'Total costs with real money, year 3', USD, 'Assumption'), ('r_even', 'B22', 'Average player money that covers the extra costs', USD, 'Model'), ('r_end3', 'D5', 'Player money at the end of year 3', USD, 'Assumption'),
                                  ('r_custs', 'B32', 'Customers of one broker', '#,##0', 'Assumption'), ('r_use', 'B33', 'Share who use it', '0%', 'Assumption'), ('r_bal', 'B34', 'Average balance there', USD, 'Assumption'), ('r_broker', 'B35', 'Player money from one broker', USD, 'Model'), ('r_brokers', 'B36', 'Brokers needed for $250 million', '0', 'Model'), ('r_broker_inc', 'B37', 'Income to us from one such broker, a year', USD, 'Model')):
        DECK[key] = (11, n, f"='Real money, upside'!{cell}", f, kind)
    for i, x_ in enumerate(('Most of this income is a charge on each move. Only a licensed broker may be allowed to collect it. If it is not allowed, income per $1,000 falls sharply.',
                            'Players who guess no better than chance lose money in our tests (Strategy test sheet). Balances shrink unless new money comes in. This sheet does not count that.',
                            'What would make us raise again: the written legal view, a signed partner letter, three paid leagues, one paid white-label pilot, and 30% of 100 or more people active on day 14.'), 38): y.cell(i, 1, x_)

    q_ = wb.create_sheet('Real-money costs', 5)
    head(q_, 'What real money would add to our costs in a year', 'Our estimates. Nobody has quoted any of them. They come on top of the base plan costs.')
    bar(q_, 5, 'Cost', 'Low', 'Plan', 'High', 'Where it comes from')
    for i, (key, n, lo, mid, hi, src) in enumerate(COSTS, 6):
        q_.cell(i, 1, n); q_.cell(i, 5, src)
        for j, v_ in enumerate((lo, mid, hi), 2): c = q_.cell(i, j, v_); c.font = BLUE; c.number_format = USD
        for col, t in (('B', 'low'), ('C', 'plan'), ('D', 'high')): DECK[f'{key}_{t}'] = (11, f'{n}, {t}', f"='Real-money costs'!{col}{i}", USD, 'Estimate')
    q_['A14'] = 'Total a year'; q_['A14'].font = BOLD
    for col, t in (('B', 'low'), ('C', 'plan'), ('D', 'high')):
        q_[f'{col}14'] = f'=SUM({col}6:{col}13)'; q_[f'{col}14'].font = BOLD; q_[f'{col}14'].number_format = USD; DECK[f'x_total_{t}'] = (11, f'Extra real-money costs, {t}', f"='Real-money costs'!{col}14", USD, 'Model')
    q_['A16'] = "Earlier versions used one total of $750,000 with no detail. This list replaces it. It lands close to the old total, and we knew that total when we wrote it, so do not read the match as proof."
    q_['A17'] = 'The one-time legal work before opening is in the base plan. Player losses and customer refunds are not in this list.'

    w = wb.create_sheet('Strategy test')
    head(w, 'What each choice did, after strict costs', f'{TEST["rules"]}. Tests on past prices through {TEST["last"]}, not customer results. These years were seen when the rules were chosen, so they flatter the pools.')
    bar(w, 4, 'Choice', 'Period', 'A year', 'Average day', 'Worst day', 'Deepest fall', 'Worst 20 days', 'Worst year', '20-day rounds that lose', 'One-year holds that lose')
    i, spot = 5, {}
    for k, n in (('green', 'Green'), ('red', 'Red'), ('vol', 'Big move'), ('spy', 'Market, held')):
        for per, d in TEST['pools'][k].items():
            w.cell(i, 1, n); w.cell(i, 2, per); spot[k, per] = i
            for j, q in enumerate(('year', 'avg_day', 'worst_day', 'deepest_fall', 'worst20', 'worst252', 'lose20', 'lose252'), 3):
                c = w.cell(i, j, None if d[q] is None else d[q] / 100); c.number_format = '0.000%' if q == 'avg_day' else '0%' if q.startswith('lose') else PCT
            i += 1
    full, vper = '2005-2026', next(iter(TEST['pools']['vol']))
    for k, per in (('green', full), ('red', full), ('vol', vper), ('spy', full)):
        for key, col, n in (('year', 'C', 'a year if held'), ('fall', 'F', 'deepest fall'), ('l252', 'J', 'one-year holds that lose'), ('worst', 'E', 'worst day')):
            DECK[f't_{k}_{key}'] = (6, f'{k} {n}, {per}', f"='Strategy test'!{col}{spot[k, per]}", '0%', 'Test')
    i += 1; bar(w, i, 'Average day', 'Right call', 'Wrong call', 'Worst day', 'On $2,500, right', 'On $2,500, wrong', 'On $2,500, worst')
    for k, d in TEST['calls'].items():
        i += 1; w.cell(i, 1, k.capitalize())
        for j, q in enumerate(('right', 'wrong', 'worst'), 2):
            w.cell(i, j, d[q] / 100).number_format = '0.00%'; w.cell(i, j + 3, f'=2500*{L(j)}{i}').number_format = USD
            DECK[f'c_{k}_{q}'] = (6, f'{k}, {q}, average day' if q != 'worst' else f'{k}, worst day', f"='Strategy test'!{L(j)}{i}", '0.0%', 'Test')
            if k == 'green': DECK[f'k_{q}'] = (5, f'Green on $2,500, {q}', f"='Strategy test'!{L(j + 3)}{i}", USD, 'Test')
    g_ = i - 3
    w.cell(i + 1, 1, '$2,500 after ten average wrong Green days'); w.cell(i + 1, 2, f'=2500*(1+C{g_})^10').number_format = USD; DECK['k_ten'] = (5, 'Left after ten wrong Green days', f"='Strategy test'!B{i + 1}", USD, 'Test')
    w.cell(i + 2, 1, 'Our planned fee to enter with $2,500'); w.cell(i + 2, 2, f"=2500*'Real-money math'!C5").number_format = USD; DECK['k_fee'] = (5, 'Our fee to enter with $2,500', f"='Strategy test'!B{i + 2}", USD, 'Model')
    i += 4; bar(w, i, '$1,000 after a year of play, 1x', 'Typical', 'Average', 'Ended lower', 'Bad case, 1 in 20')
    for k, d in TEST['players'].items():
        i += 1; w.cell(i, 1, k[0].upper() + k[1:]); w.cell(i, 2, d['typical']).number_format = USD; w.cell(i, 3, d['average']).number_format = USD; w.cell(i, 4, d['lose'] / 100).number_format = '0%'; w.cell(i, 5, d['bad_1_in_20']).number_format = USD
        key = {'random, all four': 'p_rand', 'calls the colour, right 53%': 'p_53', 'calls the colour, right 55%': 'p_55', 'S&P 500, held': 'p_spy'}.get(k)
        if key:
            DECK[key] = (6, f'$1,000 after a year: {k}, typical', f"='Strategy test'!B{i}", USD, 'Test'); DECK[key + '_lose'] = (6, f'{k}: ended lower', f"='Strategy test'!D{i}", '0%', 'Test')
    w.cell(i + 2, 1, 'Costs used: 0.05% to 0.10% on each dollar traded, 1% to 3% a year on short positions, no interest on short sales, 10% of the option price, one full day between signal and trade, 0.08% on money moved in and 0.50% a year to us.')
    w.cell(i + 3, 1, 'Big move starts on 2023-04-25, when real one-day volatility prices begin. Option prices are modelled, not fills. The clean test began on 2026-12-29 (roles/forward_log.csv).')

    o = wb.create_sheet('New game test')
    head(o, 'The new game: the balance always holds the market, a call is added on top', 'Simulated players on past days, 2005 to 2026, half the balance behind each call. The structure FAILED its own strict pass marks (roles/REGISTERED.txt, round 10). Not customer results.')
    bar(o, 4, 'Share who finish ahead of the market', *(f'{n_}, {t_}' for n_ in ('Old game', 'New game, costs as tested', 'New game, two player fees removed', 'New game, no moving costs') for t_ in ('20 days', '1 year')))
    for i, (pk, pn) in enumerate((('random', 'Picks at random'), ('50', 'Right on 50% of days'), ('55', 'Right on 55% of days')), 5):
        o.cell(i, 1, pn)
        for j, (rule, t_) in enumerate(((a_, b__) for a_ in ('old', 'tested', 'fees_off', 'free') for b__ in ('20', '252')), 2):
            c = o.cell(i, j, HOME['quoted'][pk][rule][t_] / 100); c.number_format = '0%'; DECK[f'h_{pk}_{rule}_{t_}'] = (4, f'{pn}, {rule}, {t_} days: ahead of the market', f"='New game test'!{L(j)}{i}", '0%', 'Test')
    o['A8'] = 'The free game has no moving costs. A real account would pay them, so the last two columns do not apply to real money. A second run of the last two columns gave: ' + '; '.join(f'{k__} {v__["20"]}% and {v__["252"]}%' for k__, v__ in HOME['rerun_free'].items()) + '.'
    bar(o, 10, '$1,000 after a year, costs as tested', 'Typical', 'Ended lower than they began', 'Bad case, 1 in 20', 'Typical deepest fall in the year', 'Ahead of the market')
    for i, (pk, rk, pn) in enumerate((('random', 'random', 'Picks at random'), ('50', '0.5', 'Right on 50% of days'), ('55', '0.55', 'Right on 55% of days')), 11):
        q__ = R10['players'][f'2005-2026 252d {rk}']['new 0.5']; o.cell(i, 1, pn)
        for j, (kk, v__, nf) in enumerate((('typ', q__['typical'], USD), ('low', q__['lower'] / 100, '0%'), ('bad', q__['bad20'], USD), ('fall', q__['fall'] / 100, '0%'), ('beat', q__['beat'] / 100, '0%')), 2):
            c = o.cell(i, j, v__); c.number_format = nf; DECK[f'g_{pk}_{kk}'] = (5, f'New game, {pn}, a year: {kk}', f"='New game test'!{L(j)}{i}", nf, 'Test')
    q__ = R10['players']['2005-2026 252d random']['new 0.5']; o.cell(14, 1, 'Makes no calls, so holds the market')
    for j, (kk, v__, nf) in enumerate((('typ', q__['market'], USD), ('low', q__['market_lower'] / 100, '0%'), ('bad', TEST['players']['S&P 500, held']['bad_1_in_20'], USD), ('fall', q__['market_fall'] / 100, '0%')), 2):
        c = o.cell(14, j, v__); c.number_format = nf; DECK[f'g_mkt_{kk}'] = (5, f'Market, a year: {kk}', f"='New game test'!{L(j)}14", nf, 'Test')
    bar(o, 17, '$2,500 for one day', 'Kalshi, 50 cent contract', 'New game, Green call with half the balance', 'How')
    MK, GR = TEST['calls']['market'], R10['calls']['green']
    for i, (key, n_, ka, us, how) in enumerate((('contracts', 'Contracts, fee included', '=ROUNDDOWN(2500/(0.5+0.07*0.5*0.5),0)', None, 'General fee: 0.07 x contracts x price x (1 - price)'), ('fee', 'Fee', '=ROUNDUP(0.07*B18*0.5*0.5,2)', 0, 'The free game charges nothing to move. A real account would'),
                                                ('fee_real', 'Dealing cost if it were a real account', None, '=2500*0.5*(0.0008+0.001)', 'As tested: 0.08% to us and 0.10% dealing, on half the balance'),
                                                ('right', 'If you are right', '=B18-B18*0.5-B19', f'=2500*({MK["right"]}+{GR["right"]})/100', 'Ours: average up day of the market plus the call, after strict costs inside the list'),
                                                ('wrong', 'If you are wrong', '=-B18*0.5-B19', f'=2500*({MK["wrong"]}+{GR["wrong"]})/100', 'Ours: average down day'), ('worst', 'Worst day since 2005', '=-B18*0.5-B19', f'=2500*{HOME["green_half_worst_day"]}/100', 'Ours: March 16, 2020'),
                                                ('left', 'Left after an average miss', '=2500+B22', '=2500+C22', ''), ('need', 'How often you must be right to break even', '=(B18*0.5+B19)/B18', None, 'Kalshi: cost divided by payout')), 18):
        o.cell(i, 1, n_); o.cell(i, 4, how)
        for j, (tag, x_) in enumerate((('ka', ka), ('us', us)), 2):
            if x_ is None: continue
            c = o.cell(i, j, x_); c.number_format = '#,##0' if key == 'contracts' else PCT if key == 'need' else USD2 if key == 'fee_real' else USD; DECK[f'{tag}_{key}'] = (5, f'{"Kalshi" if tag == "ka" else "New game"}, $2,500 for one day: {n_}', f"='New game test'!{L(j)}{i}", c.number_format, 'Arithmetic' if tag == 'ka' else 'Test')

    v = wb.create_sheet('SAFE')
    head(v, 'What the SAFE costs the founder', 'Post-money SAFE. Before later rounds and any option pool.')
    v['A4'] = 'Money raised'; v['B4'] = f'={R["raise"]}'; v['A5'] = 'Cap'; v['B5'] = f'={R["cap"]}'; v['A6'] = 'Investor share'; v['B6'] = '=B4/B5'; v['A7'] = 'Founder share'; v['B7'] = '=1-B6'
    for c, f in (('B4', USD), ('B5', USD), ('B6', '0.00%'), ('B7', '0.00%')): v[c].number_format = f
    v['B4'].font = v['B5'].font = LINK
    bar(v, 9, 'Cap', 150000, 250000, 500000)
    for j in (2, 3, 4): v.cell(9, j).number_format = '"Raise "$#,##0'
    for i, y in enumerate((3e6, 4e6, 5e6, 7.5e6, 10e6), 10):
        v.cell(i, 1, y).number_format = USD; v.cell(i, 1).font = BLUE
        for j in (2, 3, 4): c = v.cell(i, j, f'={L(j)}$9/$A{i}'); c.number_format = '0.00%'

    for key, cell, n, f in (('raise', 'B4', 'Money raised', USD), ('cap', 'B5', 'SAFE cap, post-money', USD), ('dilution', 'B6', 'Investor share before later rounds', '0%')): DECK[key] = (16, n, f'=SAFE!{cell}', f, 'Our decision' if key != 'dilution' else 'Model')
    for key, k, n in (('league', 'league', 'Private league, a round'), ('setup', 'setup', 'White-label setup'), ('partner', 'partner', 'White label, a month')): DECK[key] = (8, n, f'={R[k]}', USD, 'Test price')
    DECK['version'] = (8, 'Model version', VERSION, '@', 'Label')
    q = wb.create_sheet('Deck figures')
    head(q, 'Where every number of ours in the deck comes from', 'The deck is built from this sheet, so it cannot disagree with the workbook. Figures from outside sources are linked on their slide.')
    bar(q, 4, 'Name', 'First slide', 'What it is', 'Value', 'Kind')
    where = {k_: sl for sl, ks in SLIDES.items() for k_ in ks.split()}   # build_deck.py checks this map and stops if a slide moved
    missing = set(where) - set(DECK)
    assert not missing, missing
    for k_ in list(DECK): DECK[k_] = (where.get(k_, 99), *DECK[k_][1:])
    for i, (key, (sl, n, f, nf, kind)) in enumerate(sorted(DECK.items(), key=lambda x: (x[1][0], x[0])), 5):
        q.cell(i, 1, key); q.cell(i, 2, sl if sl < 99 else 'Not shown'); q.cell(i, 3, n); c = q.cell(i, 4, f); c.number_format = nf; c.font = LINK; c.alignment = Alignment(horizontal='right'); q.cell(i, 5, kind)

    for ws in wb:
        ws.sheet_view.showGridLines = False
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and c.font.name != 'Arial': c.font = F()
        ws.column_dimensions['A'].width = 48
        for j in range(2, 22): ws.column_dimensions[L(j)].width = 12 if ws['A5'].value == 'Month' else 20
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage = 'landscape', 1, 0, True
    for ws in wb:
        if ws['A5'].value == 'Month': ws.column_dimensions['B'].width, ws.column_dimensions['T'].width = 19, 16
    for ws, w_ in ((a, dict(A=52, B=14, C=16, D=14, E=26, F=70)), (wb['Deck figures'], dict(A=16, B=10, C=62, D=20, E=16)), (wb['Side by side'], dict(A=66)), (wb['Use of funds'], dict(A=60, B=14, C=58, D=32)), (wb['Three years, base'], dict(E=50)), (wb['How year 3 adds up'], dict(A=60, E=50)), (wb['Market arithmetic'], dict(A=62, F=70)), (wb['New game test'], dict(A=52)), (wb['Real money, upside'], dict(A=58, E=60)), (wb['Strategy test'], dict(A=44))):
        for k_, v_ in w_.items(): ws.column_dimensions[k_].width = v_
    wb.save(OUT); print(OUT.name)


if __name__ == '__main__':
    main()
