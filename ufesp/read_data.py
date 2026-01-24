"""
Funções
nov.22
"""

from datetime import datetime
from pathlib import Path
import pandas as pd


def update_table():
    """
    Atualiza a tabela de valores da UFESP fazendo scraping do site oficial da SEFAZ-SP.

    Esta função busca os dados mais recentes no site da Secretaria da Fazenda do Estado
    de São Paulo, processa os dados (conversões de tipo, limpeza de caracteres especiais,
    parsing de datas) e substitui completamente o arquivo CSV existente com os novos dados.

    :return: DataFrame com os dados atualizados da UFESP
    :rtype: pandas.DataFrame
    :raises ValueError: Se não for possível extrair a tabela do HTML
    :raises Exception: Para erros de conexão, parsing ou escrita do arquivo

    .. note::
       Esta função sempre faz uma requisição ao site da SEFAZ-SP, independente
       da última atualização. Use com moderação para evitar sobrecarga no servidor.

    Example::
        >>> df = update_table()
        >>> print(df.tail())
    """
    # Paths
    project_path = Path(__file__).parents[1].resolve()
    data_path = project_path / 'ufesp' / 'data'
    data_path.mkdir(exist_ok=True)

    # URL do site oficial da SEFAZ-SP
    URL = 'https://legislacao.fazenda.sp.gov.br/Paginas/ValoresDaUFESP.aspx'

    try:
        # Extrai tabelas HTML da página
        dfs = pd.read_html(URL)

        if len(dfs) < 4:
            raise ValueError(f'Esperado pelo menos 4 tabelas no HTML, encontrado {len(dfs)}')

        # Seleciona a quarta tabela (índice 3) que contém os dados da UFESP
        df = dfs[3]

        # Processa coluna de valores
        df['VALOR EM R$'] = df['VALOR EM R$'].replace(',', '', regex=True)
        df['VALOR EM R$'] = df['VALOR EM R$'].replace('\u200b', '', regex=True)
        df['VALOR EM R$'] = df['VALOR EM R$'].astype(float)
        df['VALOR EM R$'] = df['VALOR EM R$'] / 100

        # Processa coluna de período
        df['PERÍODO'] = df['PERÍODO'].replace('de ', '', regex=True)
        df['PERÍODO'] = df['PERÍODO'].replace(' a ', ' A ', regex=True)
        df['PERÍODO'] = df['PERÍODO'].replace('\u200b', '', regex=True)
        df['PERÍODO'] = df['PERÍODO'].replace('\xa0', ' ', regex=True)

        # Separa data de início e fim
        df[['data_inicio', 'data_fim']] = df['PERÍODO'].str.split('A', n=1, expand=True)

        df['data_inicio'] = df.loc[:, 'data_inicio'].str.strip()
        df['data_inicio'] = pd.to_datetime(df['data_inicio'], format='%d/%m/%Y')

        df['data_fim'] = df.loc[:, 'data_fim'].str.strip()
        df['data_fim'] = pd.to_datetime(df['data_fim'], format='%d/%m/%Y')

        # Cria coluna ano_mes
        df.loc[:, 'ano_mes'] = pd.to_datetime(df['data_inicio']).dt.to_period('M')

        # Processa coluna base legal
        df['BASE LEGAL'] = df['BASE LEGAL'].replace('\u200b', '', regex=True)
        df['base_legal'] = df.loc[:, 'BASE LEGAL'].str.strip()

        # Renomeia coluna de valor
        df.rename({'VALOR EM R$': 'valor'}, axis=1, inplace=True)

        # Seleciona apenas as colunas necessárias
        df = df[['data_inicio', 'data_fim', 'ano_mes', 'valor', 'base_legal']].copy()

        # Valida que o DataFrame não está vazio
        if df.empty:
            raise ValueError('DataFrame resultante está vazio após processamento')

        # Salva o arquivo CSV (substitui completamente o arquivo existente)
        df.to_csv(
            data_path / 'ufesp.csv',
            index=False,
            decimal=',',
        )

        return df

    except Exception as e:
        raise Exception(f'Erro ao atualizar tabela UFESP: {str(e)}') from e


def get_table():
    """
    _summary_

    :return: _description_
    :rtype: _type_
    """
    # Paths
    project_path = Path(__file__).parents[1].resolve()
    data_path = project_path / 'ufesp' / 'data'
    data_path.mkdir(exist_ok=True)

    # ddd
    df = pd.read_csv(
        data_path / 'ufesp.csv',
        parse_dates=['data_inicio', 'data_fim'],
        decimal=',',
    )
    df.loc[:, 'ano_mes'] = pd.to_datetime(df['data_inicio']).dt.to_period('M')
    return df


def get_ufesp_from_date(date):
    """
    _summary_

    :param date: _description_
    :type date: _type_
    :return: _description_
    :rtype: _type_
    """
    # Get Dataframe
    df = get_table()

    # Converte date para datetime se necessário
    if isinstance(date, str):
        date = pd.to_datetime(date)

    # Verifica se a data está fora do intervalo disponível
    min_date = df['data_inicio'].min()
    max_date = df['data_fim'].max()

    if date < min_date or date > max_date:
        update_table()
        df = get_table()  # Recarrega após atualização

    # Json
    mask = (df['data_inicio'] <= date) & (df['data_fim'] >= date)
    return df.loc[mask].to_dict('records')[0]


def get_ufesp_from_year(year):
    """
    _summary_

    :param year: _description_
    :type year: _type_
    :return: _description_
    :rtype: _type_
    """
    # Adjust Year
    year = int(year)

    # Get Dataframe
    df = get_table()

    # Create Year Columns
    df['data_inicio_year'] = pd.DatetimeIndex(df['data_inicio']).year
    df['data_fim_year'] = pd.DatetimeIndex(df['data_fim']).year

    # Verifica se o ano está fora do intervalo disponível
    min_year = df['data_inicio_year'].min()
    max_year = df['data_fim_year'].max()

    if year < min_year or year > max_year:
        update_table()
        df = get_table()  # Recarrega após atualização
        # Recria as colunas de ano
        df['data_inicio_year'] = pd.DatetimeIndex(df['data_inicio']).year
        df['data_fim_year'] = pd.DatetimeIndex(df['data_fim']).year

    # Json
    mask = (df['data_inicio_year'] <= year) & (df['data_fim_year'] >= year)
    return df.loc[mask].to_dict('records')[0]


if __name__ == '__main__':
    # Com dia (string)
    my_date_string = '2026-01-06'
    dados = get_ufesp_from_date(date=my_date_string)
    print(dados['valor'])

    # Com dia (datetime)
    my_date = datetime.strptime(my_date_string, '%Y-%m-%d')
    dados = get_ufesp_from_date(date=my_date)
    print(dados['valor'])

    # Com Ano
    my_year = 2026
    dados = get_ufesp_from_year(my_year)
    print(dados['valor'])
