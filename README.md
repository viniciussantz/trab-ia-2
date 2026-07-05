# Knowledge Shell

Shell genérica para construção de sistemas baseados em conhecimento voltados a diagnóstico, recomendação de ações e explicação do raciocínio.

O projeto foi pensado para ser reutilizável em diferentes domínios. Toda a parte específica da aplicação fica na base de conhecimento em JSON, enquanto o código da shell permanece o mesmo.

## Como funciona

A solução segue a arquitetura clássica de um sistema especialista:

- **Base de conhecimento**: armazena fatos iniciais, regras de produção e hipóteses/objetivos.
- **Motor de inferência**: executa raciocínio por encadeamento para frente, para trás e modo híbrido.
- **Mecanismo de explicação**: registra quais regras e fatos levaram a uma conclusão.
- **Interface com o usuário**: CLI para editar a base e fazer consultas diagnósticas.

Durante uma consulta, o motor tenta provar as hipóteses da base. Se faltar informação, ele solicita respostas ao usuário. Quando conclui algo, registra a trilha de inferência para responder perguntas do tipo “como chegou nisso?”.

## Estrutura do projeto

- `src/kb_shell/model.py`: define fatos, condições, regras e a base de conhecimento.
- `src/kb_shell/store.py`: faz leitura e gravação da base em JSON.
- `src/kb_shell/engine.py`: executa a inferência e monta as explicações.
- `src/kb_shell/cli.py`: expõe os comandos da shell.
- `domain/medical/knowledge_base.json`: base demonstrativa do domínio médico.
- `tests/test_kb_shell.py`: testes automatizados principais.

## Requisitos

- Python 3.14 ou superior.

## Instalação

### Opção 1: executar direto do código-fonte

```bash
PYTHONPATH=src /usr/bin/python -m kb_shell facts --kb domain/medical/knowledge_base.json
```

### Opção 2: instalar em modo editável

```bash
/usr/bin/python -m pip install -e .
```

Depois disso, o comando `knowledge-shell` fica disponível.

## Como usar

### Listar fatos

```bash
knowledge-shell facts --kb domain/medical/knowledge_base.json
```

### Listar regras

```bash
knowledge-shell rules --kb domain/medical/knowledge_base.json
```

### Fazer uma consulta diagnóstica

```bash
knowledge-shell consult --kb domain/medical/knowledge_base.json
```

Por padrão, a consulta usa o modo híbrido:

- primeiro faz inferência para frente;
- depois tenta provar os objetivos por encadeamento para trás;
- quando necessário, pergunta informações ao usuário.

### Escolher o modo de inferência

```bash
knowledge-shell consult --kb domain/medical/knowledge_base.json --mode forward
knowledge-shell consult --kb domain/medical/knowledge_base.json --mode backward
knowledge-shell consult --kb domain/medical/knowledge_base.json --mode hybrid
```

## Editando a base de conhecimento

O especialista pode alterar a base sem mexer no código-fonte.

### Adicionar ou atualizar fato inicial

```bash
knowledge-shell add-fact --kb domain/medical/knowledge_base.json febre alta
```

### Remover fato inicial

```bash
knowledge-shell remove-fact --kb domain/medical/knowledge_base.json febre
```

### Adicionar regra

```bash
knowledge-shell add-rule --kb domain/medical/knowledge_base.json R21 \
	--when febre=alta \
	--when tosse=sim \
	--then diagnosis=influenza \
	--description "Suspeita de influenza"
```

### Remover regra

```bash
knowledge-shell remove-rule --kb domain/medical/knowledge_base.json R21
```

## Formato das regras

As regras seguem o padrão:

```text
SE condição1 E condição2 E ... ENTÃO conclusão1, conclusão2, ...
```

Exemplo:

```text
SE febre = alta E tosse = sim E dor_corpo = sim E coriza = nao
ENTÃO diagnosis = gripe
```

## Base demonstrativa

A base de exemplo em `domain/medical/knowledge_base.json` contém:

- 20 regras de produção;
- mais de 30 fatos possíveis;
- 6 hipóteses de diagnóstico;
- regras de recomendação associadas aos diagnósticos.

Os diagnósticos cobertos são:

- gripe
- resfriado
- amigdalite
- sinusite
- dengue
- covid

## Segunda base de conhecimento

Para demonstrar reutilização em outro domínio, o projeto também inclui uma base de suporte técnico em `domain/technical_support/knowledge_base.json`.

Essa segunda base usa o mesmo motor e a mesma CLI, mas com outro conjunto de fatos, regras e diagnósticos, como:

- sem_internet
- wifi_fraco
- disco_cheio
- sistema_lento
- impressora_offline

## Explicação do raciocínio

Ao final da consulta, o sistema mostra como chegou a cada diagnóstico ou recomendação.

Exemplo de saída:

```text
Diagnoses found:
- diagnosis = gripe
	diagnosis = gripe foi obtido por forward usando a regra R1. Condições usadas: febre == alta, tosse == sim, dor_corpo == sim, coriza == nao.
Treatments:
- treatment = repouso
	treatment = repouso foi obtido por forward usando a regra R7. Condições usadas: diagnosis == gripe.
```

## Exemplo de uso

Se você informar fatos compatíveis com gripe, por exemplo:

- febre = alta
- tosse = sim
- dor_corpo = sim
- coriza = nao

o sistema pode concluir:

- diagnosis = gripe
- treatment = repouso
- treatment = hidratar

## Testes

Para executar os testes automatizados:

```bash
PYTHONPATH=src /usr/bin/python -m unittest discover -s tests
```

## Reutilização em outro domínio

Para usar a mesma shell em outro contexto, basta criar outro arquivo JSON de base de conhecimento com fatos, regras e hipóteses diferentes. O motor e a CLI não precisam ser alterados.

## Limitações atuais

- A interface é em linha de comando.
- A entrada livre do usuário é simples e baseada em valores textuais.
- O sistema não usa LLM nesta versão.

## Licença

Projeto acadêmico para fins de estudo e demonstração.
