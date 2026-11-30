from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    "Configurações globais da aplicação."

    # Sem a variável, vale o modo mais restrito
    ENVIRONMENT: str = "production"

    API_TITLE: str = "Joinville Data Hub"
    API_VERSION: str = "2.0.0"
    API_DESCRIPTION: str = (
        "API de dados públicos de Joinville/SC: "
        "CAGED (emprego), CEMPRE/IBGE (empresas e salários), RFB (CNPJ) e "
        "IBGE (população e PIB)."
    )

    DATABASE_URL: str  # sem padrão -> vem obrigatoriamente do .env

    # ------------------------------ Login por email ------------------------------
    # Chave do HMAC de emails, códigos e sessões. Sem ela, o login responde 503.
    SECRET_KEY: str = ""
    AUTH_SESSAO_HORAS: int = 8
    # Gmail: usuário é o endereço, senha é a "senha de app" (não a da conta).
    # Vazio em desenvolvimento = o código sai no terminal do servidor.
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USUARIO: str = ""
    SMTP_SENHA_APP: str = ""

    # ------------------------- Agente /perguntar (LLM) -------------------------
    # Vazio = rota /perguntar desligada (503). A chave vem só do .env.
    GEMINI_API_KEY: str = ""
    # Lite: mesma resposta nos testes manuais, ~2 s contra ~2 min do flash
    # (escolher ferramenta e resumir números não pede o modelo maior)
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    # Teto de idas e voltas modelo -> ferramenta por pergunta
    AGENTE_MAX_PASSOS: int = 5
    # Raciocínio interno do modelo (Gemini 3.x): minimal, low, medium, high.
    # Escolher ferramenta e resumir números não pede raciocínio longo; "minimal"
    # corta a latência. Vazio = padrão do modelo (modelos 2.5 não aceitam).
    AGENTE_THINKING_LEVEL: str = "minimal"
    AGENTE_TIMEOUT_MS: int = 10000
    AGENTE_TENTATIVAS: int = 3
    # Cada pergunta custa uma chamada paga ao LLM: limites contra abuso
    AGENTE_LIMITE_POR_MINUTO: int = 5
    AGENTE_LIMITE_DIARIO: int = 200

    # Novo CAGED: microdados no FTP do Ministério do Trabalho
    CAGED_FTP_HOST: str = "ftp.mtps.gov.br"
    CAGED_FTP_DIRETORIO: str = "pdet/microdados/NOVO CAGED"
    # Microdados do CAGED usam o código IBGE sem dígito verificador
    CAGED_MUNICIPIO_JOINVILLE: int = 420910

    # Código IBGE completo de Joinville (usado no CEMPRE/SIDRA e no IBGE)
    IBGE_MUNICIPIO_JOINVILLE: int = 4209102

    IBGE_BASE_URL: str = "https://servicodados.ibge.gov.br/api/v1"
    IBGE_SIDRA_URL: str = "https://apisidra.ibge.gov.br"
    CEMPRE_BASE_URL: str = "https://apisidra.ibge.gov.br"

    # Novo CAGED é mensal -> checar uma vez ao dia, às 2h (horário de Brasília)
    SCHEDULER_CAGED_HORA: int = 2

    # CEMPRE é anual -> roda todo dia 1º às 3h
    SCHEDULER_CEMPRE_DIA: int = 1
    SCHEDULER_CEMPRE_HORA: int = 3
    SCHEDULER_IBGE_DIA: int = 1
    SCHEDULER_IBGE_HORA: int = 5

    # -------------------- RFB (Receita Federal Brasileira) --------------------
    # Servidor de arquivos da RFB, com uma pasta por competência (AAAA-MM)
    RFB_BASE_URL: str = "https://arquivos.receitafederal.gov.br"
    RFB_WEBDAV_PATH: str = "/public.php/webdav"

    # Token do link público (vem do .env). Vazio por padrão para a API e o CI
    # subirem sem ele; o collector da RFB recusa rodar se estiver vazio.
    RFB_SHARE_TOKEN: str = ""

    # Código de Joinville na tabela própria da RFB (não é o código IBGE).
    # Texto, e não inteiro, para preservar zeros à esquerda.
    RFB_MUNICIPIO_JOINVILLE: str = "8179"

    # Pasta dos downloads, apagada ao fim de cada execução (está no .gitignore)
    RFB_PASTA_TEMP: str = "data/rfb_temp"

    # Servidor da RFB é lento e instável: timeout alto e novas tentativas
    RFB_TIMEOUT_SEGUNDOS: int = 300
    RFB_TENTATIVAS: int = 3

    # Linhas do CSV lidas por vez; cada bloco é filtrado e descartado
    RFB_TAMANHO_BLOCO: int = 500_000

    # Publicação mensal sem data exata -> job todo dia 15 às 4h
    SCHEDULER_RFB_DIA: int = 15
    SCHEDULER_RFB_HORA: int = 4
    # ----------------------------- fim do bloco RFB ------------------------------

    # Origens liberadas no CORS (front Nexus). No .env, usar formato JSON:
    # CORS_ORIGINS=["http://localhost:3000","https://nexus.exemplo.com"]
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    DEBUG: bool = False
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("SMTP_SENHA_APP")
    @classmethod
    def _sem_espacos(cls, valor: str) -> str:
        # O Google mostra a senha de app em quatro grupos separados por espaço
        return "".join(valor.split())

    @property
    def em_desenvolvimento(self) -> bool:
        return self.ENVIRONMENT in ("development", "test")


settings = Settings()
