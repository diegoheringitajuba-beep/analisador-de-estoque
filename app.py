# app.py - VERSÃO FINAL COM SOMA POR COLUNA

import os
import pandas as pd
from flask import Flask, render_template, request, flash

app = Flask(__name__)
app.secret_key = 'sua_chave_secreta_pode_ser_qualquer_coisa'

# (O dicionário COLUMN_MAPPINGS permanece o mesmo)
COLUMN_MAPPINGS = {
    'myrp': {
        'referencia': 'Referência', 'descricao': 'Descrição do Produto', 'cor': 'Código da cor',
        'tamanho': 'Código do tamanho', 'quantidade': 'Qtd. em Estoque', 'grupo': 'Grupo',
        'subgrupo': 'Subgrupo', 'categoria': 'Categoria', 'subcategoria': 'Subcategoria',
        'colecao': 'Coleção', 'genero': None
    },
    'bi': {
        'referencia': 'Produto Cód', 'descricao': 'Produto', 'cor': 'Cor',
        'tamanho': 'Tamanho', 'quantidade': 'Estoque Total', 'grupo': 'Grupo',
        'subgrupo': 'Subgrupo', 'categoria': 'Tipo Produto', 'subcategoria': 'Pirâmide',
        'colecao': 'Coleção Comercial', 'genero': 'Gênero'
    }
}

def processar_arquivo_estoque(caminho_do_arquivo, tipo_fonte):
    try:
        mapping = COLUMN_MAPPINGS[tipo_fonte]
        df = pd.read_excel(caminho_do_arquivo)
        df.columns = df.columns.str.strip()
        
        colunas_necessarias = [v for v in mapping.values() if v is not None]
        colunas_faltantes = [col for col in colunas_necessarias if col not in df.columns]
        if colunas_faltantes:
            return None, None, f"Erro ({tipo_fonte.upper()}): Colunas não encontradas: {', '.join(colunas_faltantes)}."

        opcoes_filtro = {}
        colunas_dropdown = ['grupo', 'subgrupo', 'categoria', 'subcategoria', 'colecao', 'genero']
        for chave in colunas_dropdown:
            nome_coluna = mapping.get(chave)
            if nome_coluna and nome_coluna in df:
                opcoes = sorted([str(item) for item in df[nome_coluna].dropna().unique()])
                opcoes_filtro[chave] = opcoes
            else:
                opcoes_filtro[chave] = []

        ordem_tamanhos_letra = ['XP', 'P', 'M', 'G', 'XG', 'XXG', 'EXG']
        dados_para_template = []

        for referencia_val, group_df in df.groupby(mapping['referencia']):
            descricao_produto = group_df[mapping['descricao']].iloc[0]
            tabela_ref = group_df.pivot_table(index=mapping['cor'], columns=mapping['tamanho'], values=mapping['quantidade'], aggfunc='sum', fill_value=0)
            tabela_ref.index.name = None
            tabela_ref.columns = tabela_ref.columns.astype(str)
            
            is_letra = any(str(col).upper() in ordem_tamanhos_letra for col in tabela_ref.columns)
            if is_letra:
                colunas_ordenadas = sorted([t for t in tabela_ref.columns], key=lambda x: ordem_tamanhos_letra.index(x.upper()) if x.upper() in ordem_tamanhos_letra else float('inf'))
            else:
                colunas_ordenadas = sorted([col for col in tabela_ref.columns], key=lambda x: int(float(x.replace(',', '.'))) if x.replace(',', '').replace('.', '').isdigit() else float('inf'))
            
            tabela_ref = tabela_ref[colunas_ordenadas]
            tabela_ref['TOTAL'] = tabela_ref.sum(axis=1)
            tabela_ref = tabela_ref.astype(int)
            
            # --- !! NOVA LÓGICA PARA CALCULAR O RODAPÉ !! ---
            rodape_soma = tabela_ref.sum().to_list()
            rodape_final = ['TOTAIS'] + rodape_soma
            
            dados_filtro = {}
            for chave, nome_coluna in mapping.items():
                if chave != 'quantidade' and nome_coluna and nome_coluna in group_df:
                    valores_unicos = group_df[nome_coluna].dropna().unique()
                    dados_filtro[chave] = '|'.join(map(str, valores_unicos)).upper()
            
            box_data = {
                'titulo': f"<b>Referência: {referencia_val}</b> - {descricao_produto}", 
                'cabecalhos': [''] + list(tabela_ref.columns), 
                'linhas': tabela_ref.reset_index().values.tolist(), 
                'rodape': rodape_final, # Adiciona o rodapé aos dados
                'filtros': dados_filtro
            }
            dados_para_template.append(box_data)

        if not dados_para_template:
            return None, None, "Não foram encontrados dados."
        
        return dados_para_template, opcoes_filtro, "Arquivo processado com sucesso!"

    except Exception as e:
        return None, None, f"Ocorreu um erro inesperado: {e}"

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        source_type = request.form.get('source_type')
        if not source_type:
             flash('Erro: Não foi possível identificar a fonte de dados.')
             return render_template('index.html')

        if 'file' not in request.files or request.files['file'].filename == '':
            flash('Nenhum arquivo selecionado')
            return render_template('index.html')

        arquivo = request.files['file']
        if arquivo and arquivo.filename.endswith('.xlsx'):
            os.makedirs("uploads", exist_ok=True)
            caminho_salvo = os.path.join("uploads", arquivo.filename)
            arquivo.save(caminho_salvo)
            dados, opcoes, mensagem = processar_arquivo_estoque(caminho_salvo, source_type)
            os.remove(caminho_salvo)
            flash(mensagem.replace('\n', '<br>'))
            return render_template('index.html', boxes_data=dados, filter_options=opcoes)
        else:
            flash('Formato de arquivo inválido! Por favor, envie um arquivo .xlsx')
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)