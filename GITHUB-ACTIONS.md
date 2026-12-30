# Publicar o Horizon no GitHub Actions + GitHub Pages (grátis)

O workflow `.github/workflows/daily-briefing.yml` roda todo dia às **05:00 (horário de Brasília)** na nuvem (para ficar pronto antes das 7h):
gera o briefing com **Gemini** (API key gratuita do Google AI Studio), manda no WhatsApp se os secrets
estiverem configurados, publica os resumos de volta no repositório e faz deploy do site no **GitHub Pages**.
Também pode ser disparado manualmente em **Actions → Briefing diario → Run workflow**.

## Passo a passo (uma vez)

1. Crie um repositório **vazio e público** no GitHub (sugestão de nome: `horizon-briefing`). Não marque
   "Add a README".

2. No terminal, dentro de `C:\Users\ADVOGADOS\Desktop\Horizon`:

   ```powershell
   git remote add origin https://github.com/SEU_USUARIO/horizon-briefing.git
   git push -u origin main
   ```

   O Git Credential Manager vai abrir o navegador para você entrar no GitHub.

3. Crie uma API key gratuita do Gemini em `https://aistudio.google.com/apikey` e cadastre em
   **Settings → Secrets and variables → Actions → New repository secret**:

   - `GOOGLE_API_KEY` = sua chave do Gemini (obrigatório).
   - Canal principal (opcional) — os canais são tentados em cascata **WhatsApp → Telegram → e-mail**:
     - WhatsApp: `WHATSAPP_PHONE` (`+55DDDNUMERO`) e `CALLMEBOT_APIKEY`.
     - Telegram: `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
     - E-mail: `SMTP_USER`, `SMTP_PASSWORD` e `EMAIL_TO` (opcionais: `SMTP_HOST`, `SMTP_PORT`). No Gmail, use uma senha de app.

4. Ative o Pages em **Settings → Pages → Build and deployment → Source: GitHub Actions**.

5. Vá em **Actions → Briefing diario (Horizon + Pages) → Run workflow** para testar. O site fica em
   `https://SEU_USUARIO.github.io/horizon-briefing/`.

## Observações

- O agendamento do GitHub Actions pode atrasar alguns minutos (é normal em horário de pico).
- O repositório público significa que os resumos também ficam públicos.
- O login do ChatGPT (plano) não funciona de forma confiável no Actions; por isso a nuvem usa o Gemini.
- Limites do plano gratuito do Gemini podem ser atingidos em dias com muitas notícias; se acontecer,
  reduza o número de fontes ou use uma chave paga.
- A tarefa local do Windows ("Horizon Diario 7h") pode ser desativada depois que a nuvem estiver
  funcionando: `Disable-ScheduledTask -TaskName "Horizon Diario 7h"`.
- O arquivo `data/config.cloud.json` é a configuração usada na nuvem (mesmas fontes e perfis);
  a configuração local continua em `data/config.json`.
