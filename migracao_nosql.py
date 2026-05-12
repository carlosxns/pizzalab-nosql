import psycopg2
from pymongo import MongoClient

# =====================================================================
# 1. CONFIGURAÇÕES E CREDENCIAIS
# =====================================================================
URL_POSTGRES = "postgresql://postgres.onjzwnfxoyfmyspunxbg:Tw9risCGZhWqMQQx@aws-1-sa-east-1.pooler.supabase.com:5432/postgres"
URL_MONGO = "mongodb+srv://carlosxns_db_user:cmtcxkwVbYVRXnxd@pizzalabcluster.kfuzc2w.mongodb.net/"

def realizar_migracao():
    try:
        print("Iniciando o caminhão de mudança de dados do Pizzalab...\n")
        
        # Conectando nos dois bancos
        conn_pg = psycopg2.connect(URL_POSTGRES)
        cursor_pg = conn_pg.cursor()
        
        cliente_mongo = MongoClient(URL_MONGO)
        db_mongo = cliente_mongo['PizzalabDB']

        # =====================================================================
        # ETAPA 1: MIGRAR CLIENTES (Tabela: cliente)
        # =====================================================================
        print("[1/3] Extraindo e migrando CLIENTES...")
        cursor_pg.execute("""
            SELECT json_build_object(
                '_id', id_cliente, 
                'nome', nome, 
                'telefone', telefone, 
                'endereco', endereco
            ) FROM cliente;
        """)
        clientes = [registo[0] for registo in cursor_pg.fetchall()]
        
        db_mongo['clientes'].delete_many({})
        if clientes:
            db_mongo['clientes'].insert_many(clientes)
            print(f"      -> {len(clientes)} clientes migrados com sucesso!")

        # =====================================================================
        # ETAPA 2: MIGRAR PRODUTOS (Tabela: produto)
        # =====================================================================
        print("[2/3] Extraindo e migrando PRODUTOS (Cardápio)...")
        cursor_pg.execute("""
            SELECT json_build_object(
                '_id', id_produto, 
                'nome_pizza', nome_pizza, 
                'tamanho', tamanho, 
                'preco_base', preco_base
            ) FROM produto;
        """)
        produtos = [registo[0] for registo in cursor_pg.fetchall()]
        
        db_mongo['produtos'].delete_many({})
        if produtos:
            db_mongo['produtos'].insert_many(produtos)
            print(f"      -> {len(produtos)} produtos migrados com sucesso!")

        # =====================================================================
        # ETAPA 3: MIGRAR PEDIDOS E ITENS (Tabelas: pedido + item_pedido)
        # =====================================================================
        print("[3/3] Extraindo e desnormalizando PEDIDOS e ITENS...")
        cursor_pg.execute("""
            SELECT json_build_object(
                '_id', p.id_pedido,
                'cliente_id', p.id_cliente,
                'data_pedido', p.data_pedido,
                'valor_total', p.valor_total,
                'status', p.status,
                'itens', (
                    SELECT json_agg(
                        json_build_object(
                            'produto_id', ip.id_produto,
                            'quantidade', ip.quantidade,
                            'preco_unitario', ip.preco_unitario
                        )
                    )
                    FROM item_pedido ip
                    WHERE ip.id_pedido = p.id_pedido
                )
            )
            FROM pedido p;
        """)
        pedidos = [registo[0] for registo in cursor_pg.fetchall()]
        
        db_mongo['pedidos'].delete_many({})
        if pedidos:
            db_mongo['pedidos'].insert_many(pedidos)
            print(f"      -> {len(pedidos)} pedidos desnormalizados e migrados com sucesso!")

        print("\n[SUCESSO] 🎉 A migração completa do ecossistema Pizzalab foi finalizada!")

    except Exception as e:
        print(f"\n[ERRO] Ocorreu um problema durante a migração: {e}")
    
    finally:
        if 'conn_pg' in locals():
            cursor_pg.close()
            conn_pg.close()
        if 'cliente_mongo' in locals():
            cliente_mongo.close()

if __name__ == "__main__":
    realizar_migracao()