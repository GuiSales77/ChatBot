import logging
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

TELEGRAM_TOKEN = "8274299266:AAFEZHvrH4Ohw1U1UcxXpQojjlzUoS25Lzo" 
FIPE_API_BASE_URL = "https://parallelum.com.br/fipe/api/v1"
VEICULO = "carros"

MARCAS_POPULARES_CODIGOS = [
    '59',
    '21',
    '22',
    '7',
    '45',
    '57',
    '44',
    '48',
    '33',
    '43',
]

MARCA, MODELO, ANO = range(3)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

def get_fipe_data(url):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Erro ao acessar a API FIPE: {e}")
        return None

async def list_all_brands(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("⏳ Buscando TODAS as marcas disponíveis. Isso pode ser uma lista longa...")
    
    url = f"{FIPE_API_BASE_URL}/{VEICULO}/marcas"
    marcas_completas = get_fipe_data(url)
    
    if not marcas_completas:
        await update.message.reply_text("❌ Não foi possível carregar as marcas. Verifique sua conexão ou a API FIPE.")
        return 
        
    marcas_completas.sort(key=lambda x: int(x['codigo']))

    marcas_list = [f"{m['codigo']} - {m['nome']}" for m in marcas_completas]
    marcas_text = "\n".join(marcas_list)
    
    await update.message.reply_text(
        "LISTA COMPLETA DE MARCAS FIPE\n\n"
        "Copie o código que aparece ao lado da marca que você deseja:\n\n"
        f"{marcas_text}"
    )

async def start_fipe(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message.text.startswith('/voltar'):
        await update.message.reply_text("🔄 Voltando para a lista inicial de Marcas.")

    await update.message.reply_text("👋 Olá! Vamos começar a consulta FIPE para CARROS.")
    await update.message.reply_text("⏳ Buscando marcas disponíveis...")
    
    url = f"{FIPE_API_BASE_URL}/{VEICULO}/marcas"
    marcas_completas = get_fipe_data(url)
    
    if not marcas_completas:
        await update.message.reply_text("❌ Não foi possível carregar as marcas. Verifique sua conexão ou a API FIPE.")
        return ConversationHandler.END
    
    popular_codes_set = set(MARCAS_POPULARES_CODIGOS)
    
    marcas_filtradas = [m for m in marcas_completas if m['codigo'] in popular_codes_set]
    marcas_filtradas.sort(key=lambda x: int(x['codigo']))
    
    if not marcas_filtradas:
        await update.message.reply_text(
            "⚠️ Nenhuma das marcas foi encontrada na API FIPE. "
            "Use o comando **/listartodas** para ver os códigos corretos."
        )
        return ConversationHandler.END

    context.user_data['marcas'] = {str(m['codigo']): m['nome'] for m in marcas_filtradas}
    
    marcas_list = [f"{m['codigo']} - {m['nome']}" for m in marcas_filtradas]
    marcas_text = "\n".join(marcas_list)
    
    await update.message.reply_text(
        "🚘 Consulta Tabela FIPE (CARROS)\n"
        "Qual a marca? Digite o código.\n\n"
        "Marcas (ordenadas por código):\n"
        f"{marcas_text}"
    )
    return MARCA

async def get_marca(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    codigo_marca = update.message.text.strip()
    
    if codigo_marca not in context.user_data.get('marcas', {}):
        await update.message.reply_text("Código da marca inválido. Por favor, digite um código numérico válido da lista.")
        return MARCA
        
    context.user_data['marca_cod'] = codigo_marca
    context.user_data['marca_nome'] = context.user_data['marcas'][codigo_marca]
    
    await update.message.reply_text(f"⏳ Buscando modelos para {context.user_data['marca_nome']}...")
    
    url = f"{FIPE_API_BASE_URL}/{VEICULO}/marcas/{codigo_marca}/modelos"
    data = get_fipe_data(url)
    
    if not data or not data.get('modelos'):
        await update.message.reply_text("❌ Não foi possível carregar os modelos para esta marca.")
        return ConversationHandler.END
        
    data['modelos'].sort(key=lambda x: int(x['codigo']))
        
    context.user_data['modelos'] = {str(m['codigo']): m['nome'] for m in data['modelos']}
    
    modelos_list = [f"{m['codigo']} - {m['nome']}" for m in data['modelos'][:25]]
    modelos_text = "\n".join(modelos_list)
    
    await update.message.reply_text(
        f"Modelo para {context.user_data['marca_nome']}? Digite o código.\n\n"
        f"Modelos (ordenados por código):\n{modelos_text}\n..."
    )
    return MODELO

async def get_modelo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    codigo_modelo = update.message.text.strip()
    
    if codigo_modelo not in context.user_data.get('modelos', {}):
        await update.message.reply_text("Código do modelo inválido. Por favor, digite um código numérico válido da lista.")
        return MODELO
    
    context.user_data['modelo_cod'] = codigo_modelo
    context.user_data['modelo_nome'] = context.user_data['modelos'][codigo_modelo]
    codigo_marca = context.user_data['marca_cod']
    
    await update.message.reply_text(f"⏳ Buscando todos os anos disponíveis para este modelo...")
    
    url = f"{FIPE_API_BASE_URL}/{VEICULO}/marcas/{codigo_marca}/modelos/{codigo_modelo}/anos"
    anos_completos = get_fipe_data(url)
    
    if not anos_completos:
        await update.message.reply_text("❌ Não foi possível carregar os anos para este modelo.")
        return ConversationHandler.END
        
    filtered_anos = anos_completos

    def sort_anos(item):
        year_str, type_code_str = item['codigo'].split('-')
        try:
            year = int(year_str)
        except ValueError:
            year = 99999 
        return (-year, int(type_code_str)) 
    
    filtered_anos.sort(key=sort_anos) 
    
    context.user_data['anos'] = {str(a['codigo']): a['nome'] for a in filtered_anos}
    
    anos_list = [f"{a['codigo']} - {a['nome']}" for a in filtered_anos] 
    anos_text = "\n".join(anos_list)
    
    await update.message.reply_text(
        f"Ano/Combustível para {context.user_data['modelo_nome']}? Digite o código.\n\n"
        f"Anos Disponíveis (do mais novo para o mais antigo):\n{anos_text}"
    )
    return ANO

async def get_ano_e_valor(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    codigo_ano = update.message.text.strip()
    
    if codigo_ano not in context.user_data.get('anos', {}):
        await update.message.reply_text("Código do ano inválido. Por favor, digite um código de ano/combustível válido da lista.")
        return ANO
        
    context.user_data['ano_nome'] = context.user_data['anos'][codigo_ano]
    codigo_marca = context.user_data['marca_cod']
    codigo_modelo = context.user_data['modelo_cod']
    
    await update.message.reply_text(f"⏳ Buscando o valor final FIPE...")
    
    url = f"{FIPE_API_BASE_URL}/{VEICULO}/marcas/{codigo_marca}/modelos/{codigo_modelo}/anos/{codigo_ano}"
    valor_fipe = get_fipe_data(url)
    
    if not valor_fipe or 'Valor' not in valor_fipe:
        await update.message.reply_text("❌ Não foi possível obter o valor FIPE. Tente novamente mais tarde.")
    else:
        response_text = (
            "✅ Tabela FIPE Encontrada\n\n"
            f"Marca: {valor_fipe.get('Marca')}\n"
            f"Modelo: {valor_fipe.get('Modelo')}\n"
            f"Ano Modelo: {valor_fipe.get('AnoModelo')} ({valor_fipe.get('Combustivel')})\n"
            f"Mês Referência: {valor_fipe.get('MesReferencia')}\n"
            f"Código FIPE: {valor_fipe.get('CodigoFipe')}\n"
            f"💰 Valor Médio: {valor_fipe.get('Valor')}\n\n"
            "Digite /voltar para recomeçar a consulta de marcas."
        )
        await update.message.reply_text(response_text)
        
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text('Consulta FIPE cancelada. Digite **/start** para começar novamente.')
    return ConversationHandler.END

def main() -> None:
    
    application = Application.builder().token(TELEGRAM_TOKEN).build()

    fipe_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start_fipe),
            CommandHandler("voltar", start_fipe)
        ], 
        states={
            MARCA: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_marca)], 
            MODELO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_modelo)],
            ANO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_ano_e_valor)], 
        },
        fallbacks=[
            CommandHandler("cancelar", cancel),
            CommandHandler("voltar", start_fipe)
        ], 
    )

    application.add_handler(CommandHandler("listartodas", list_all_brands))
    application.add_handler(fipe_handler)

    print(f"Bot FIPE (Clean) está rodando...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()