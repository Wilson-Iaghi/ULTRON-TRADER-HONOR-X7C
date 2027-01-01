"""Texto do dashboard Multiativos, somente leitura."""
def format_multiativos(scan=None,macro=None):
    lines=["MULTIATIVOS B3/ETF • SOMENTE LEITURA • PAPER ONLY","Sem ordem, sem corretora, sem autoridade de execução."]
    if not scan:
        lines.append("Scanner aguardando atualização. Sem chave brapi ou dado vencido = VETO.")
    else:
        for i,row in enumerate(scan.get("ranking",[])[:11],1):
            status="PERMISSIVO" if row.get("permissive") else "VETO: "+",".join(row.get("veto_reasons") or ["indisponivel"])
            price=row.get("price"); price_txt=f"R$ {price:.2f}" if isinstance(price,(int,float)) else "preço indisponível"
            lines.append(f"{i}. {row.get('symbol')} {price_txt} score {row.get('score',0)} • {status}")
    if macro:
        bcb=macro.get("bcb") or {}; fred=macro.get("fred") or {}
        if bcb: lines.append(f"Macro BCB: Selic {bcb['selic_meta']['value']:.2f}% • IPCA mês {bcb['ipca_mensal']['value']:.2f}% • PTAX R$ {bcb['ptax']['value']:.4f}")
        else: lines.append("Macro BCB: indisponível • VETO macro")
        if fred: lines.append(f"Macro FRED: Fed Funds {fred['fed_funds']['value']:.2f}%")
        else: lines.append("Macro FRED: sem chave/indisponível • placeholder fail-closed")
    lines.append("Sentinel/Risk soberanos; scanner não libera entrada.")
    return "\n".join(lines)
