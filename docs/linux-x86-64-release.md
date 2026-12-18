# Linux x86-64 nativo e RecompLauncher

**Status: sem release nativo.** O port que já chega à primeira fase executa
`dmhost` e os módulos ARM64 em QEMU. A RTX 3060 recebe Vulkan via Venus,
mas isso não torna nativo o código do jogo. A branch Linux não substitui
o port Android, o manifesto da raiz ou o fluxo de releases dele.

## Trabalho ainda necessário

1. Gerar código x86-64 para os módulos ARM64, preservando ABI, TLS,
   estado de execução e transições entre o código do jogo e o host.
   O runtime atual executa os módulos diretamente: usa trampolins ARM64
   em `host/entry.S` e `gfx/nvn/nvn_{entry,thunks}.S`, contexto ARM64 de
   sinais em `host/dm_uc.h` e slots específicos do guest em `host/loader.c`.
   Trocar o compilador do host não traduz esses módulos.
2. Ligar o runtime nativo aos serviços de gráficos, entrada, áudio e saves.
   Antes do jogo, validar a chamada de ida e volta e o isolamento de TLS
   com um programa sintético. Depois validar a primeira fase sem QEMU,
   em sessão Linux real, com controle e áudio audível.
3. Implementar o contrato do pacote: `alexkidd --game-dir PASTA` abre os
   dados locais do usuário; o script passa `DM_ROMFS`, `DM_SAVE` e
   `DM_TEMP`. O formato definitivo da pasta depende do runtime nativo.
4. Empacotar só código redistribuível e suas licenças. Não incluir
   arquivos do jogo, chaves, módulos extraídos nem shaders derivados.

## Preparação do catálogo (não publica)

```sh
python3 tools/package-linux-x86-64.py --runtime /caminho/alexkidd \
  --version 1.0.0 --license /caminho/LICENSE
```

A ferramenta verifica o cabeçalho ELF x86-64 e só coloca no tar o
executável, manifesto, script e licenças selecionadas. A verificação do
ELF não comprova execução nativa do jogo: o teste da fase sem QEMU é
obrigatório. Saves e cache ficam em `RECOMPLAUNCHER_DATA` e não no pacote.

Use **Settings → Developers → Developer tools → Add a build** em uma
instalação limpa. Teste jogar e manter o save ao atualizar. Quando houver
um build pronto, publique um release estável no GitHub e [envie a entrada
Linux separada](https://recomplauncher.com/submit?lang=pt-BR), com o padrão
`AlexKiddRecomp-v*-Linux-x86_64.tar.xz`. A listagem depende do catálogo.
Para os usuários que habilitaram atualização automática, cada versão
reconhecida com o mesmo padrão poderá aparecer após a verificação do
catálogo. Veja o [SDK oficial](https://github.com/elripalda/RecompLauncher/blob/main/docs/DEVELOPERS.md).
