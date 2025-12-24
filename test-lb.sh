echo "=== ФИНАЛЬНЫЙ ТЕСТ БАЛАНСИРОВКИ ==="
echo ""

VM1_COUNT=0
VM2_COUNT=0

for i in {1..12}; do
  RESPONSE=$(curl -s http://130.193.45.3)
  
  if [[ "$RESPONSE" == *"BACKEND 1"* ]]; then
    echo "Запрос $i: ВМ 1"
    ((VM1_COUNT++))
  elif [[ "$RESPONSE" == *"BACKEND 2"* ]]; then
    echo "Запрос $i: ВМ 2"
    ((VM2_COUNT++))
  else
    echo "Запрос $i: $RESPONSE"
  fi
  
  sleep 0.5
done

echo ""
echo "СТАТИСТИКА:"
echo "ВМ 1: $VM1_COUNT запросов"
echo "ВМ 2: $VM2_COUNT запросов"
echo "Соотношение: $((VM1_COUNT * 100 / 12))% : $((VM2_COUNT * 100 / 12))%"
echo ""