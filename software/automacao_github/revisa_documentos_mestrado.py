#!/usr/bin/env python3
"""Atualiza os documentos do PPCA sem tocar nos originais e envia novas cópias ao Drive."""
import argparse, json, os
from pathlib import Path
from docx import Document
from pptx import Presentation
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

PANEL="https://agro.engsoft7.com.br/"
STREAMLIT="https://soja-para.streamlit.app/"
API="https://api.engsoft7.com.br/docs"
REPO="https://github.com/engsoft7/dissertacao-soja-ia"
PLAY="https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt"
DOI="https://doi.org/10.5281/zenodo.21285918"

def para_text(p, text, italic_offline=False):
    rs=p.runs
    if italic_offline and len(rs)>=3 and "offline" in text:
        a,b=text.split("offline",1); rs[0].text=a; rs[1].text="offline"; rs[1].italic=True; rs[2].text=b
        for r in rs[3:]: r.text=""
    elif rs:
        rs[0].text=text
        for r in rs[1:]: r.text=""
    else: p.add_run(text)

def cell_text(c,text):
    p=c.paragraphs[0]
    if p.runs:
        p.runs[0].text=text
        for r in p.runs[1:]: r.text=""
    else: p.add_run(text)
    for p in c.paragraphs[1:]:
        for r in p.runs: r.text=""

def revise_dissertation(src,dst):
    d=Document(src)
    para_text(d.paragraphs[269],f"Em atenção aos princípios de ciência aberta e reprodutibilidade, os códigos-fonte utilizados na coleta, no tratamento e na modelagem dos dados, bem como a base de dados construída para o estado do Pará, encontram-se disponíveis publicamente no repositório {REPO}, sob licença MIT, com versão arquivada e identificador persistente no Zenodo (DOI 10.5281/zenodo.21285918). Os dados da base nacional, por serem de terceiros, não são redistribuídos: o repositório disponibiliza rotina para obtê-los junto à fonte original (VON BLOH et al., 2023). As demais fontes empregadas são de acesso aberto, conforme indicado nas Tabelas 2 e 4.")
    p=("O componente de software compreende quatro elementos integrados. O primeiro é o painel web principal de estimativa da produtividade municipal, desenvolvido em React, TypeScript, Vite e Recharts e publicado em "+PANEL+", que permite consultar estimativas por município e safra, visualizar séries históricas e indicadores do produto. Mantém-se, como interface complementar de consulta e conferência, o painel em Streamlit, disponível em "+STREAMLIT+". O segundo é um aplicativo móvel nativo para Android, construído em Kotlin com Jetpack Compose, distribuído pela Google Play Store e também como APK na seção de versões do repositório; o identificador do pacote é com.agrointeligencia.app. A consulta à estimativa e o resumo financeiro podem operar offline, enquanto as demais funcionalidades dependem de conexão quando consultam serviços externos. O terceiro é uma interface de programação de aplicações (API) REST, implementada com FastAPI e documentada em "+API+", que expõe estimativas e serviços de apoio a clientes externos. O quarto é uma rotina de atualização automatizada, implementada por meio do GitHub Actions, que monitora revisões da Produção Agrícola Municipal na interface SIDRA do IBGE, coleta variáveis ambientais de safras novas no Google Earth Engine e submete alterações ao repositório como solicitação de integração auditável. A safra de 2025 foi incorporada por essa rotina, em execução manual. Essa incorporação ocorre numa base própria do produto, separada da base congelada sobre a qual esta pesquisa foi conduzida: os resultados científicos apresentados neste texto permanecem reprodutíveis sobre os 415 registros de 2001 a 2024, enquanto o produto opera sobre 451 registros, de 2001 a 2025. Na validação leave-one-year-out da base operacional de 451 registros, as métricas gravadas no repositório são RMSE de 412,8 kg/ha, MAE de 296,0 kg/ha, R² de 0,2533 e erro relativo de 13,64%; o modelo de referência alcança R² de 0,2532, resultado praticamente igual. Essas métricas operacionais não substituem nem alteram os resultados da base congelada de 415 registros apresentados na Tabela 6. A rotina existe porque a estatística de referência não é definitiva na primeira divulgação: a política de revisão do IBGE situa a Produção Agrícola Municipal entre as pesquisas de revisão programada, com os dados do ano t revistos quando da divulgação do ano t+1 (IBGE, 2018, p. 22-23). Como extensão feita após a análise principal, e publicada na versão v2.5.0 do repositório (DOI 10.5281/zenodo.24201917), o painel, a API e o aplicativo atendem também Mato Grosso, Maranhão, Tocantins e Rondônia, com a mesma conta e uma base por estado montada pela mesma coleta, 350 municípios ao todo: nos dois primeiros, onde a Seção 7 relata ganho sobre o modelo de referência, a correção aprendida o acrescenta à estimativa; nos dois últimos, como no Pará, a estimativa quase coincide com a referência, exibida ao lado. Na data desta atualização (2 de dezembro de 2026), a versão corrente do repositório é v2.7.2 e a do aplicativo é 2.10.2; a versão v2.7.1, correspondente ao aplicativo 2.10.1, permanece identificada como a versão congelada associada ao texto e aos resultados científicos aqui apresentados.")
    para_text(d.paragraphs[271],p,True)
    old="Na versão v2.7.1 do repositório (DOI 10.5281/zenodo.24294668), que corresponde à versão 2.10.1 do aplicativo, as fotografias e as marcações passaram a servir apenas à contagem e deixaram de ser guardadas no aparelho."
    tail=old+" Na versão v2.7.2 do repositório, correspondente ao aplicativo 2.10.2, foi acrescentada a exportação e a restauração manual do Caderno da Safra por arquivo JSON. O backup contém somente os lançamentos do caderno; não inclui localização, fotografias nem dados de conta. Os registros continuam armazenados localmente e não há sincronização automática em nuvem."
    para_text(d.paragraphs[273],d.paragraphs[273].text.replace(old,tail))
    p=d.paragraphs[275].text.replace("um caderno da safra, mantido apenas no aparelho, que registra plantio, insumos, operações, colheita e vendas, calcula o custo por hectare e por saca, compara a produtividade colhida com a estimada e confere cada data de plantio com o calendário e com o zoneamento;","um caderno da safra, cujos registros são armazenados localmente no aparelho, que registra plantio, insumos, operações, colheita e vendas, calcula o custo por hectare e por saca, compara a produtividade colhida com a estimada e confere cada data de plantio com o calendário e com o zoneamento; a partir da versão 2.10.2 do aplicativo (repositório v2.7.2), permite exportar e restaurar manualmente os lançamentos por backup JSON, sem sincronização automática em nuvem;")
    para_text(d.paragraphs[275],p)
    para_text(d.paragraphs[283],d.paragraphs[283].text+" Na versão 2.10.2 do aplicativo, a exportação e a restauração do Caderno da Safra por JSON também contam com validações automatizadas da estrutura e dos campos do arquivo antes da substituição dos registros locais.")
    d.save(dst)

def revise_annex(src,dst):
    a=Document(src)
    cell_text(a.tables[0].rows[8].cells[1],"Painel web principal de acesso livre; painel complementar em Streamlit; aplicativo Android na Google Play Store e APK nas versões do repositório; repositório público de código-fonte sob licença MIT, com documentação de uso e versão arquivada com DOI permanente.")
    cell_text(a.tables[0].rows[9].cells[1],f"Painel principal: {PANEL} / Painel complementar Streamlit: {STREAMLIT} / Repositório, código-fonte e APK: {REPO} / API: {API} / Aplicativo Android: {PLAY} / Versão arquivada: {DOI}")
    for c in a.tables[2].rows[1].cells:
        t=c.text
        t=t.replace("(iv) um painel web de acesso público, desenvolvido em Python com a biblioteca Streamlit, que entrega a estimativa por município e safra, o histórico oficial e as métricas de validação, além da estimativa do preço da soja no Pará descrita no item (v);",f"(iv) um painel web principal de acesso público, desenvolvido em React, TypeScript, Vite e Recharts, publicado em {PANEL}, que apresenta estimativas por município e safra, séries históricas e indicadores do produto; mantém-se também um painel complementar em Streamlit, disponível em {STREAMLIT}, para consulta e conferência;")
        t=t.replace("de um caderno da safra mantido apenas no aparelho, com o custo por hectare e por saca e a conferência de cada data de plantio com o calendário e o zoneamento,","de um caderno da safra com armazenamento local, que registra operações e custos por hectare e por saca e confere cada data de plantio com o calendário e o zoneamento; desde a versão 2.10.2 do aplicativo (repositório v2.7.2), permite exportação e restauração manual dos lançamentos por backup JSON, sem sincronização automática em nuvem, ")
        t=t.replace("e (viii) documentação de uso.","e (viii) documentação de uso. Na data desta atualização (2 de dezembro de 2026), a versão corrente do repositório é v2.7.2 e a versão do aplicativo Android é 2.10.2 (pacote com.agrointeligencia.app), distribuída pela Google Play Store e também como APK nas versões do repositório. A versão congelada que corresponde aos resultados científicos da dissertação é v2.7.1 (aplicativo 2.10.1). A base operacional contém 451 registros (2001–2025) e apresenta RMSE de 412,8 kg/ha, MAE de 296,0 kg/ha, R² de 0,2533 e erro relativo de 13,64%; o modelo de referência tem R² de 0,2532. Esses números são distintos dos resultados da base científica congelada de 415 registros (2001–2024), que permanecem os apresentados na dissertação.")
        cell_text(c,t)
    a.save(dst)

def shape_text(sh, lines):
    tf=sh.text_frame; old=list(tf.paragraphs)
    for i,line in enumerate(lines):
        p=old[i] if i<len(old) else tf.add_paragraph()
        if p.runs:
            p.runs[0].text=line
            for r in p.runs[1:]: r.text=""
        else: p.add_run().text=line
    for p in old[len(lines):]:
        for r in p.runs: r.text=""

def revise_slides(src,dst):
    p=Presentation(src)
    s=p.slides[10]
    for sh in s.shapes:
        if not hasattr(sh,"text"): continue
        if sh.text.startswith("Figura 4: Painel web"): shape_text(sh,["Figura 4: Painel principal — React (agro.engsoft7.com.br)"])
        elif sh.text.startswith("Base de dados aberta"): shape_text(sh,["Base de dados aberta","415 registros congelados (2001–2024); 451 no produto (2001–2025)"])
        elif sh.text.startswith("Painel web"): shape_text(sh,["Painel principal","React/TypeScript · agro.engsoft7.com.br"])
        elif sh.text.startswith("Aplicativo e API"): shape_text(sh,["Aplicativo e API","Android 2.10.2 · Kotlin/Compose · FastAPI"])
        elif sh.text.startswith("Código aberto"): shape_text(sh,["Código aberto","MIT · v2.7.2 · DOI 10.5281/zenodo.21285918"])
    s=p.slides[11]
    for sh in s.shapes:
        if not hasattr(sh,"text"): continue
        if sh.text.startswith("Painel web — soja-para.streamlit.app"): shape_text(sh,["Painel principal — React"])
        elif sh.text.startswith("Figura 5: Painel web"): shape_text(sh,["Figura 5: Painel principal — histórico e estimativa"])
        elif sh.text.startswith("Figura 6: Painel web"): shape_text(sh,["Figura 6: Painel principal — calculadora de viabilidade"])
    s=p.slides[14]
    for sh in s.shapes:
        if not hasattr(sh,"text"): continue
        if sh.text.startswith("Aplicativo — Janela de plantio"): shape_text(sh,["Aplicativo — Janela de plantio, alertas, caderno da safra (backup JSON) e resumo"])
        elif sh.text=="Caderno da safra": shape_text(sh,["Caderno da safra · backup JSON"])
    s=p.slides[16]
    for sh in s.shapes:
        if not hasattr(sh,"text"): continue
        if sh.text=="3" and sh.left/914400>15: shape_text(sh,["4"])
        elif sh.text.startswith("entregas: base aberta, painel web e aplicativo"): shape_text(sh,["componentes: base aberta, painel web, aplicativo e API"])
    s=p.slides[20]
    for sh in s.shapes:
        if hasattr(sh,"text") and sh.text.startswith("OBRIGADO!"):
            shape_text(sh,["OBRIGADO!","Perguntas e contribuições da banca são bem-vindas.","Código: github.com/engsoft7/dissertacao-soja-ia","Painel: agro.engsoft7.com.br  |  API: api.engsoft7.com.br/docs","Android: Google Play · com.agrointeligencia.app"])
    p.save(dst)

def upload(files,parent_id):
    raw=os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
    creds=service_account.Credentials.from_service_account_info(json.loads(raw),scopes=["https://www.googleapis.com/auth/drive"])
    drive=build("drive","v3",credentials=creds,cache_discovery=False)
    q=f"name = 'VERSOES_ATUALIZADAS' and '{parent_id}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    found=drive.files().list(q=q,pageSize=100,fields="files(id)",supportsAllDrives=True,includeItemsFromAllDrives=True).execute().get("files",[])
    folder=found[0]["id"] if found else drive.files().create(body={"name":"VERSOES_ATUALIZADAS","mimeType":"application/vnd.google-apps.folder","parents":[parent_id]},fields="id",supportsAllDrives=True).execute()["id"]
    for f in files:
        name=f.name
        q=f"name = '{name}' and '{folder}' in parents and trashed = false"
        exists=drive.files().list(q=q,pageSize=10,fields="files(id)",supportsAllDrives=True,includeItemsFromAllDrives=True).execute().get("files",[])
        if exists:
            stem,suffix=f.stem,f.suffix; n=2
            while True:
                name=f"{stem}_r{n}{suffix}"
                q=f"name = '{name}' and '{folder}' in parents and trashed = false"
                if not drive.files().list(q=q,pageSize=10,fields="files(id)",supportsAllDrives=True,includeItemsFromAllDrives=True).execute().get("files",[]): break
                n+=1
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document" if f.suffix==".docx" else "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        r=drive.files().create(body={"name":name,"parents":[folder],"mimeType":mime},media_body=MediaFileUpload(str(f),mimetype=mime,resumable=True),fields="id,name,webViewLink",supportsAllDrives=True).execute()
        print("UPLOAD_OK",r.get("name"),r.get("webViewLink",""))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input-dir",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    ap.add_argument("--upload",action="store_true")
    x=ap.parse_args(); x.output_dir.mkdir(parents=True,exist_ok=True)
    d=x.input_dir/"1_Dissertacao_MLS.docx"; a=x.input_dir/"2_Anexo_01_Produto_Tecnico_MLS.docx"; s=x.input_dir/"3_Dissertacao_MLS.pptx"
    if not all(z.exists() for z in (d,a,s)): raise FileNotFoundError("Um dos três documentos originais não foi exportado.")
    out=[x.output_dir/"1_Dissertacao_MLS_REV_2026-12-02.docx",x.output_dir/"2_Anexo_01_Produto_Tecnico_MLS_REV_2026-12-02.docx",x.output_dir/"3_Dissertacao_MLS_REV_2026-12-02.pptx"]
    revise_dissertation(d,out[0]); revise_annex(a,out[1]); revise_slides(s,out[2])
    if not all(f.exists() and f.stat().st_size>0 for f in out): raise RuntimeError("Falha ao gerar uma versão revisada.")
    print("REVIEW_OK: três documentos gerados.")
    if x.upload: upload(out,os.environ["GOOGLE_DRIVE_FOLDER_ID"])
if __name__=="__main__": main()
