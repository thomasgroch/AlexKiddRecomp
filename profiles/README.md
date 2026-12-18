# Perfil Android de referência

`android.tsv` é uma **cópia de referência** do arquivo gerado pelo
porter experimental durante o port (`status experimental`, pacote
`org.nx2a.t010025d01221a000`, orientação `landscape`).

Ele está aqui só como referência: o porter experimental **regenera**
esse arquivo (e o perfil provisório completo) a partir do survey do seu
próprio NSP. Não é preciso copiar este arquivo para lugar nenhum para
buildar — rode o porter com o seu próprio jogo e as suas próprias
chaves, como descrito no README principal.

O porter regenera o `game.tsv` do build local com os IDs do dump do jogador.

## Perfil do CI

`010025D01221A000/` reúne os metadados que o CI usa para compilar o host
Android da versão **1.1.0 (v65536)**. O port local continua gerando o
perfil e o pacote de dados a partir do dump de cada jogador.
