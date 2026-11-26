#!/bin/bash
# ============================================================
#  update_derby_locations.sh
#
#  Atualiza as localizações das tabelas no Derby de
#  caminhos locais (/tmp/hive_warehouse/...) para s3://.
#
#  DEVE ser executado com o HMS PARADO para evitar lock do Derby.
#
#  Uso:
#    bash sql/update_derby_locations.sh
# ============================================================

set -e

echo "Parando o Hive Metastore..."
docker stop hive-metastore

echo "Atualizando localizações no Derby..."
docker run --rm \
  --volumes-from hive-metastore \
  apache/hive:3.1.3 \
  /bin/bash -c "java -cp '/opt/hive/lib/*' org.apache.derby.tools.ij" << 'SQL'
CONNECT 'jdbc:derby:/tmp/hive_metastore_db';

-- BRONZE
UPDATE SDS SET LOCATION='s3://bronze/regioes/'          WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='regioes'           AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/lojas/'             WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='lojas'             AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/categorias_produto/' WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='categorias_produto' AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/produtos/'          WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='produtos'           AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/formas_pagamento/'  WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='formas_pagamento'   AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/clientes/'          WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='clientes'           AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/pedidos/'           WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='pedidos'            AND D.NAME='bronze');
UPDATE SDS SET LOCATION='s3://bronze/itens_pedido/'      WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='itens_pedido'       AND D.NAME='bronze');

-- PRATA
UPDATE SDS SET LOCATION='s3://prata/regioes/'            WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='regioes'           AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/lojas/'              WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='lojas'             AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/categorias_produto/'  WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='categorias_produto' AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/produtos/'           WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='produtos'           AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/formas_pagamento/'   WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='formas_pagamento'   AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/clientes/'           WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='clientes'           AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/pedidos/'            WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='pedidos'            AND D.NAME='prata');
UPDATE SDS SET LOCATION='s3://prata/itens_pedido/'       WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='itens_pedido'       AND D.NAME='prata');

-- OURO
UPDATE SDS SET LOCATION='s3://ouro/dim_produto/'         WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='dim_produto'        AND D.NAME='ouro');
UPDATE SDS SET LOCATION='s3://ouro/dim_loja/'            WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='dim_loja'           AND D.NAME='ouro');
UPDATE SDS SET LOCATION='s3://ouro/dim_tipo_pagamento/'  WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='dim_tipo_pagamento' AND D.NAME='ouro');
UPDATE SDS SET LOCATION='s3://ouro/dim_tempo/'           WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='dim_tempo'          AND D.NAME='ouro');
UPDATE SDS SET LOCATION='s3://ouro/fato_vendas/'         WHERE SD_ID=(SELECT T.SD_ID FROM TBLS T JOIN DBS D ON T.DB_ID=D.DB_ID WHERE T.TBL_NAME='fato_vendas'        AND D.NAME='ouro');

EXIT;
SQL

echo "Reiniciando Hive Metastore..."
docker start hive-metastore
echo "Aguardando HMS iniciar..."
sleep 15

echo "✓ Localizações atualizadas. Verificando via Trino..."
docker exec trino trino -e "SHOW SCHEMAS IN hive;"
docker exec trino trino -e "SELECT '\''bronze\'' AS camada, TBL_NAME FROM hive.bronze.regioes LIMIT 0;" 2>/dev/null \
  && echo "✓ Tabelas acessíveis no Trino" \
  || echo "Verifique com: docker exec -it trino trino"
