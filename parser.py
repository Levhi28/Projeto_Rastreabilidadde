import re
import os

def parse_log_file(filepath):
    """Le um arquivo de log ATE e retorna dicionario com dados extraidos."""
    content = None
    encoding_usado = None

    for enc in ['gbk', 'gb2312', 'latin-1', 'utf-8']:
        try:
            with open(filepath, 'r', encoding=enc, errors='replace') as f:
                content = f.read()
            encoding_usado = enc
            break
        except Exception as e:
            continue

    if not content or len(content.strip()) == 0:
        return None

    def extract(pattern, text, default=''):
        try:
            m = re.search(pattern, text, re.MULTILINE | re.DOTALL)
            return m.group(1).strip() if m else default
        except:
            return default

    # Tenta varios padroes para cada campo (formatos podem variar)
    project = (
        extract(r'项目名称[:\s]*\[([^\]]+)\]', content) or
        extract(r'Project[:\s]*\[([^\]]+)\]', content) or
        extract(r'\[([^\]]*ChargingTest[^\]]*)\]', content)
    )
    batch = (
        extract(r'批次号[:\s]*\[([^\]]+)\]', content) or
        extract(r'Batch[:\s]*\[([^\]]+)\]', content)
    )
    material = (
        extract(r'物料编码[:\s]*\[([^\]]+)\]', content) or
        extract(r'Material[:\s]*\[([^\]]+)\]', content)
    )
    station = (
        extract(r'测试站别[:\s]*\[([^\]]+)\]', content) or
        extract(r'Station[:\s]*\[([^\]]+)\]', content)
    )
    jig = (
        extract(r'机架号[:\s]*\[([^\]]+)\]', content) or
        extract(r'Jig[:\s]*\[([^\]]+)\]', content)
    )
    line = (
        extract(r'线体名[:\s]*\[([^\]]+)\]', content) or
        extract(r'Line[:\s]*\[([^\]]+)\]', content)
    )
    operator = (
        extract(r'操作员[:\s]*\[([^\]]+)\]', content) or
        extract(r'Operator[:\s]*\[([^\]]+)\]', content)
    )
    test_time = (
        extract(r'测试时间[:\s]*\[([^\]]+)\]', content) or
        extract(r'Test Time[:\s]*\[([^\]]+)\]', content)
    )
    duration = (
        extract(r'测试总时间[:\s]*\[(\d+)\]', content) or
        extract(r'Total Time[:\s]*\[(\d+)\]', content) or
        '0'
    )
    result = (
        extract(r'测试结果[:\s]*\[(PASS|FAIL)\]', content) or
        extract(r'Result[:\s]*\[(PASS|FAIL)\]', content)
    )
    fail_item = (
        extract(r'失败项[:\s]*\[([^\]]*)\]', content) or
        extract(r'Fail Item[:\s]*\[([^\]]*)\]', content)
    )

    # SN da placa - tenta varios padroes
    sn_board = ''
    for pat in [
        r'测试项名称[:\s]*\[Scan the motherboard SN\][^\[]*值[:\s]*\[([^\]]+)\]',
        r'Scan the motherboard SN[^\[]*值[:\s]*\[([^\]]+)\]',
        r'Scan the motherboard SN[^\[]*\nValue[:\s]*\[([^\]]+)\]',
        r'motherboard SN.*?\[([A-Z0-9]{10,})\]',
    ]:
        sn_board = extract(pat, content)
        if sn_board:
            break

    # BTMAC
    btmac = ''
    for pat in [
        r'测试项名称[:\s]*\[Scan BTMAC\][^\[]*值[:\s]*\[([^\]]+)\]',
        r'Scan BTMAC[^\[]*值[:\s]*\[([^\]]+)\]',
        r'BTMAC.*?\[([0-9A-Fa-f:]{12,17})\]',
    ]:
        btmac = extract(pat, content)
        if btmac:
            break

    # RFID
    rfid = extract(r'测试项名称[:\s]*\[RFID\][^\[]*值[:\s]*\[([^\]]+)\]', content)

    # Se nao achou SN, usa o nome do arquivo
    if not sn_board:
        sn_board = os.path.basename(filepath).replace('.txt', '').replace('.log', '')

    # Extrai passos do teste
    steps = []
    for m in re.finditer(
        r'测试项名称[:\s]*\[([^\]]+)\][^\[]*值[:\s]*\[([^\]]*)\][^\[]*上限[:\s]*\[([^\]]*)\][^\[]*下限[:\s]*\[([^\]]*)\][^\[]*测试状态[:\s]*\[(PASS|FAIL)\][^\[]*测试用时[:\s]*\[([^\]]+)\]',
        content, re.DOTALL
    ):
        steps.append({
            'name': m.group(1).strip(), 'value': m.group(2).strip(),
            'upper': m.group(3).strip(), 'lower': m.group(4).strip(),
            'status': m.group(5).strip(), 'duration': m.group(6).strip(), 'type': 'test'
        })

    for m in re.finditer(
        r'动作名称[:\s]*\[([^\]]+)\][^\[]*值[:\s]*\[([^\]]*)\][^\[]*测试状态[:\s]*\[(PASS|FAIL)\][^\[]*测试用时[:\s]*\[([^\]]+)\]',
        content, re.DOTALL
    ):
        steps.append({
            'name': m.group(1).strip(), 'value': m.group(2).strip(),
            'upper': '', 'lower': '',
            'status': m.group(3).strip(), 'duration': m.group(4).strip(), 'type': 'action'
        })

    total_steps  = len(steps)
    passed_steps = sum(1 for s in steps if s['status'] == 'PASS')
    failed_steps = total_steps - passed_steps

    # Se nao achou resultado no texto mas tem no caminho da pasta
    if not result:
        caminho = filepath.replace('\\', '/').lower()
        if '/passed/' in caminho or '/passed\\' in caminho.replace('/', '\\'):
            result = 'PASS'
        elif '/failed/' in caminho or '/failed\\' in caminho.replace('/', '\\'):
            result = 'FAIL'
        else:
            result = 'UNKNOWN'

    return {
        'filename':      os.path.basename(filepath),
        'project':       project,
        'batch':         batch,
        'material':      material,
        'station':       station,
        'jig':           jig,
        'line':          line,
        'operator':      operator,
        'test_time':     test_time,
        'duration_s':    int(duration) if str(duration).isdigit() else 0,
        'result':        result,
        'fail_item':     fail_item,
        'sn_board':      sn_board,
        'btmac':         btmac,
        'rfid':          rfid,
        'total_steps':   total_steps,
        'passed_steps':  passed_steps,
        'failed_steps':  failed_steps,
        'steps':         steps,
    }
