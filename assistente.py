import requests
import json
import re
from datetime import datetime
import pytz # <<<<< NOVO IMPORT

# Função para traduzir o código do tempo (sem mudanças)
def interpretar_weather_code(code):
    codes = {
        0: "Céu limpo", 1: "Principalmente limpo", 2: "Parcialmente nublado",
        3: "Nublado", 45: "Nevoeiro", 48: "Nevoeiro com geada",
        51: "Chuvisco leve", 53: "Chuvisco moderado", 55: "Chuvisco denso",
        61: "Chuva leve", 63: "Chuva moderada", 65: "Chuva forte",
        80: "Pancadas de chuva leves", 81: "Pancadas de chuva moderadas",
        82: "Pancadas de chuva violentas", 95: "Trovoada leve ou moderada"
    }
    return codes.get(code, "Condição desconhecida")

# Ferramenta de Previsão do Tempo (sem mudanças)
def get_weather_forecast(cidade):
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={cidade}&count=1&language=pt&format=json"
        geo_response = requests.get(geo_url, timeout=10)
        geo_response.raise_for_status()
        geo_data = geo_response.json()

        if not geo_data.get("results"):
            raise ValueError(f"A cidade '{cidade}' não foi encontrada.")

        location = geo_data["results"][0]
        latitude = location["latitude"]
        longitude = location["longitude"]

        forecast_url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=America/Sao_Paulo"
        )
        forecast_response = requests.get(forecast_url, timeout=10)
        forecast_response.raise_for_status()
        forecast_data = forecast_response.json()
        
        daily_forecast = forecast_data["daily"]
        weather_description = interpretar_weather_code(daily_forecast["weather_code"][0])
        
        result = {
            "cidade": location["name"],
            "temperatura_max": f"{daily_forecast['temperature_2m_max'][0]}°C",
            "temperatura_min": f"{daily_forecast['temperature_2m_min'][0]}°C",
            "condicao": weather_description
        }
        
        return json.dumps(result)

    except (requests.exceptions.RequestException, ValueError) as e:
        error_message = f"Erro ao processar a cidade '{cidade}': {e}"
        return json.dumps({"erro": error_message})

# <<<<< MUDANÇA 1: A NOVA FERRAMENTA >>>>>
def get_horario_atual(fuso_horario="America/Sao_Paulo"):
    """
    Retorna a data e hora atuais para um fuso horário específico.
    """
    try:
        tz = pytz.timezone(fuso_horario)
        agora = datetime.now(tz)
        horario_formatado = agora.strftime("%A, %d de %B de %Y, %H:%M:%S")
        
        result = {
            "horario_formatado": horario_formatado,
            "fuso_horario": fuso_horario
        }
        return json.dumps(result, ensure_ascii=False)
    except pytz.UnknownTimeZoneError:
        return json.dumps({
            "erro": f"Desculpe, o fuso horário '{fuso_horario}' é inválido."
        })

# <<<<< MUDANÇA 2: O NOVO PROMPT DE SISTEMA >>>>>
SYSTEM_PROMPT = """<|start|>system<|message|>
Você é um assistente prestativo com acesso a várias ferramentas. Seu trabalho é identificar a intenção do usuário e responder em formato JSON para chamar a ferramenta apropriada.

# Ferramenta 1: Previsão do Tempo
Se o usuário pedir a previsão do tempo, use esta estrutura:
{"tool_name": "get_weather_forecast", "parameters": {"cidade": "NOME_DA_CIDADE_EXTRAIDA"}}

# Ferramenta 2: Data e Hora
Se o usuário perguntar a data, hora ou horas, use esta estrutura. O fuso horário é opcional. Se não for especificado, não inclua o campo.
{"tool_name": "get_horario_atual", "parameters": {"fuso_horario": "FUSO_HORARIO_IDENTIFICADO"}}

# Regra de Erro
Se você não conseguir identificar qual ferramenta usar ou se faltarem informações, retorne:
{"tool_name": "error", "message": "Desculpe, não entendi sua solicitação."}

Responda APENAS com o objeto JSON. Não adicione nenhum outro texto.
<|end|>"""

# O histórico de conversa agora começa com o novo prompt
conversation_history = [SYSTEM_PROMPT]

# Função para falar com o Ollama (sem mudanças)
def talk_to_ollama(prompt):
    api_url = "http://localhost:11434/api/generate"
    payload = {"model": "gpt-oss:20b", "prompt": prompt, "stream": False}
    try:
        response = requests.post(api_url, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result['response']
    except requests.exceptions.RequestException:
        return '{"tool_name": "error", "message": "Erro de conexão com o Ollama."}'

# <<<<< MUDANÇA 3 E 4: MAIN DINÂMICO E QUADRO DE FERRAMENTAS >>>>>
def main():
    """Loop principal da conversa."""
    
    # <<<<< O QUADRO DE FERRAMENTAS >>>>>
    tools_available = {
        "get_weather_forecast": get_weather_forecast,
        "get_horario_atual": get_horario_atual,
    }

    print("Assistente multifuncional iniciado! Digite 'sair' para terminar.")
    
    while True:
        user_input = input("\n> Você: ")
        if user_input.lower() == 'sair':
            break

        user_prompt = f"<|start|>user<|message|>{user_input}<|end|><|start|>assistant"
        conversation_history.append(user_prompt)
        full_prompt = "".join(conversation_history[-5:])
        ai_response = talk_to_ollama(full_prompt)
        
        final_response = ""
        try:
            tool_call = json.loads(ai_response)
            tool_name = tool_call.get("tool_name")
            
            # <<<<< O CHÃO DE FÁBRICA DINÂMICO >>>>>
            if tool_name in tools_available:
                # Pega a função correta do dicionário
                function_to_call = tools_available[tool_name]
                
                # Pega os parâmetros do JSON
                parameters = tool_call.get("parameters", {})
                
                # Chama a função dinamicamente com os parâmetros
                tool_result_str = function_to_call(**parameters)
                tool_result = json.loads(tool_result_str)

                # Formata a resposta final de acordo com a ferramenta usada
                if "erro" in tool_result:
                    final_response = tool_result["erro"]
                elif tool_name == "get_weather_forecast":
                    final_response = (
                        f"A previsão para {tool_result.get('cidade')} hoje é: "
                        f"{tool_result.get('condicao')}, com temperatura máxima de "
                        f"{tool_result.get('temperatura_max')} e mínima de "
                        f"{tool_result.get('temperatura_min')}."
                    )
                elif tool_name == "get_horario_atual":
                    final_response = (
                        f"A data e hora para o fuso {tool_result.get('fuso_horario')} é: "
                        f"{tool_result.get('horario_formatado')}."
                    )

            elif tool_name == "error":
                final_response = tool_call.get("message", "Ocorreu um erro desconhecido.")
            else:
                final_response = ai_response

        except json.JSONDecodeError:
            final_response = ai_response
            
        print(f"\n> Assistente: {final_response}")
        conversation_history.append(f"<|start|>assistant<|message|>{final_response}<|end|>")

if __name__ == "__main__":
    main()
