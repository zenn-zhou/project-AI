import pandas as pd

# Criar dados de exemplo seguindo a estrutura da Base de Dados
data = {
    'Nome': ['Alice Ferreira', 'Bruno Santos', 'Carla Mendes', 'David Antunes'],
    'Status': ['Active', 'Active', 'Active', 'Active'],
    'Skills': ['Cashier, Meat', 'Stock', 'Fish, Bread', 'Cashier, Stock'],
    'End_Date': ['2027-01-01', 'None', '2026-12-31', 'None'],
    'Ferias': ['2, 3, 4', 'None', '15, 16', '10']
}

df = pd.DataFrame(data)
df.to_excel('modelo_staff.xlsx', index=False)
print("✅ Ficheiro 'modelo_staff.xlsx' criado com sucesso!")