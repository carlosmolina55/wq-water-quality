from machine import Pin, ADC
import time

# ======================================================
# HERRAMIENTA DE CALIBRACIÓN FÁCIL (SENSOR OXÍGENO)
# ======================================================

# Configuración del Hardware
adc_oxigeno = ADC(Pin(26))  # Pin 26 es el ADC0
CONVERSION_FACTOR = 3.3 / 65535 

def leer_promedio(lecturas=20):
    """Toma 20 fotos rápidas al sensor y saca la media para que el número no baile"""
    suma = 0
    for _ in range(lecturas):
        suma += adc_oxigeno.read_u16()
        time.sleep(0.05) # Pausa cortita
    media = suma / lecturas
    return media * CONVERSION_FACTOR

# ======================================================
# INICIO DEL ASISTENTE
# ======================================================
print("\n" + "="*40)
print("   ASISTENTE DE CALIBRACIÓN DE OXÍGENO")
print("="*40)
print("1. Saca el sensor del agua.")
print("2. Sécalo suavemente con un papel si está mojado.")
print("3. Déjalo AL AIRE LIBRE (sin tocar nada).")
print("4. No toques el cable mientras medimos.")
print("\nEmpezando a medir en 3 segundos...")
time.sleep(3)

print("\n--- Buscando estabilidad (Midiendo en milivoltios) ---")

try:
    while True:
        # 1. Medimos
        voltaje = leer_promedio(50)  # Leemos 50 veces para ser precisos
        milivoltios = voltaje * 1000 # Convertimos a mV que es más fácil de leer
        
        # 2. Mostramos el resultado bonito
        print(f"👉 Lectura actual: {milivoltios:.1f} mV  (Espera a que este número deje de subir/bajar)")
        
        # 3. Esperamos un poco para no agobiar
        time.sleep(1)

except KeyboardInterrupt:
    # Esto pasa cuando tu compañero le da al botón STOP rojo en Thonny
    print("\n" + "="*40)
    print("✅ CALIBRACIÓN FINALIZADA")
    print("="*40)
    print("El número que debes pasar al grupo es la última lectura estable.")
    print(f"Ejemplo: Si se quedó quieto en {milivoltios:.0f} mV, ese es el dato.")
    print("Sustituye 'CALIBRACION_OD_AIRE_MV' en el código principal por ese número.")
    print("="*40)