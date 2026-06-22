from machine import Pin, ADC
import network
import urequests
import time
import os

# ============================================================
# 1. CONFIGURACIÓN GENERAL
# ============================================================
SSID = "vivo V50 Lite 5G"          # Tu Red
PASSWORD = "BlancaMovil"           # Tu Contraseña

# ThingSpeak
THINGSPEAK_URL_BASE = "https://api.thingspeak.com/update"
API_KEY = "0S4M2XTSJ8MV0652"

# Frecuencia de medición
TIEMPO_ENTRE_MEDICIONES = 300  # 300 segundos = 5 minutos

# Nombre del archivo para guardar datos en la Pico
ARCHIVO_CSV = "datos_experimento.csv"

# IMPORTANTE: Ale mete aquí el valor en mV del sensor de OD al aire
# Este es el valor que usarás para el 100% de saturación.
CALIBRACION_OD_AIRE_MV = 260  

# ============================================================
# 2. CONFIGURACIÓN DE SENSORES Y CALIBRACIÓN
# ============================================================
adc_oxigeno = ADC(Pin(26))
adc_orp = ADC(Pin(27))
adc_ph = ADC(Pin(28))

CONVERSION_FACTOR = 3.3 / 65535

# --- VARIABLES DE CALIBRACIÓN (MODIFICABLES) ---

# Ecuaciones fijas (No tocar)
A_PH = -0.165
B_PH = 2.685

A_ORP = 1.971429
B_ORP = 1301.428571

# ============================================================
# 3. FUNCIONES AUXILIARES
# ============================================================

def inicializar_csv():
    """Crea el archivo CSV y pone la cabecera si no existe"""
    try:
        # Intentamos leer el archivo para ver si existe
        os.stat(ARCHIVO_CSV)
    except OSError:
        # Si da error es que no existe, lo creamos con cabecera
        print("Creando archivo CSV nuevo...")
        with open(ARCHIVO_CSV, "w") as f:
            f.write("Timestamp,pH,ORP_mV,OD_Porc,Enviado_WiFi\n")

def guardar_datos_csv(ph, orp, od, enviado):
    """Guarda una línea de datos en el archivo local"""
    try:
        with open(ARCHIVO_CSV, "a") as f:
            timestamp = time.time()
            estado_wifi = "SI" if enviado else "NO"
            # Formato: tiempo, ph, orp, od, se_envio
            linea = "{},{:.2f},{:.1f},{:.3f},{}\n".format(
                timestamp, ph, orp, od, estado_wifi
            )
            f.write(linea)
        print("💾 Datos guardados en memoria local (CSV).")
    except Exception as e:
        print("❌ Error guardando en CSV:", e)

def leer_promedio(adc_obj, lecturas=50):
    """Lee el sensor 50 veces y devuelve la media para quitar ruido"""
    suma = 0
    for _ in range(lecturas):
        suma += adc_obj.read_u16()
        time.sleep(0.01) # Pequeña pausa de 10ms entre lecturas
    media = suma / lecturas
    return media * CONVERSION_FACTOR

def gestionar_wifi(wlan):
    """Intenta reconectar si se ha caído, sin bloquear el programa"""
    if not wlan.isconnected():
        print("⚠️ WiFi desconectado. Intentando reconectar en segundo plano...")
        try:
            wlan.connect(SSID, PASSWORD)
            # No esperamos con un while loop para no detener la medición
        except Exception as e:
            print("Error al solicitar conexión:", e)
    return wlan.isconnected()

# ============================================================
# 4. PROGRAMA PRINCIPAL
# ============================================================

# Inicialización
print("Iniciando sistema...")
inicializar_csv()

# Configurar WiFi una vez al principio
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
gestionar_wifi(wlan) # Primer intento de conexión

print("Esperando 5 segundos de estabilización...")
time.sleep(5)

# Bucle Infinito
while True:
    try:
        print("\n" + "="*30)
        print("Iniciando ciclo de medición...")
        
        # 1. LEER SENSORES (Con promedio de 50 muestras)
        # ------------------------------------------------
        
        # pH
        # Ecuación: pH = (2.685 - V) / 0.165
        v_ph = leer_promedio(adc_ph)
        ph_valor = (B_PH - v_ph) / abs(A_PH)
        
        # ORP
        # Ecuación: ORP = (V_mV - 1301.428571) / 1.971429
        v_orp = leer_promedio(adc_orp)
        v_orp_mv = v_orp * 1000
        orp_valor = (v_orp_mv - B_ORP) / A_ORP
        
        # Oxígeno Disuelto
        # Ecuación: % = (V_mV / V_calibracion) * 100
        v_od = leer_promedio(adc_oxigeno)
        v_od_mv = v_od * 1000
        od_porcentaje = (v_od_mv / CALIBRACION_OD_AIRE_MV) * 100
        
        print(f"Lecturas -> pH: {ph_valor:.2f} | ORP: {orp_valor:.1f} mV | OD: {od_porcentaje:.2f} %")

        # 2. GESTIONAR WIFI Y ENVIAR
        # ------------------------------------------------
        enviado_ok = False
        
        # Verificamos estado del WiFi. Si está caído, intenta reconectar pero NO para el script.
        conectado = gestionar_wifi(wlan)
        
        if conectado:
            try:
                # Construimos la URL
                url = "{}?api_key={}&field1={:.2f}&field2={:.1f}&field3={:.3f}".format(
                    THINGSPEAK_URL_BASE, API_KEY, ph_valor, orp_valor, od_porcentaje
                )
                res = urequests.get(url)
                if res.status_code == 200:
                    print("✅ Enviado a ThingSpeak correctamente.")
                    enviado_ok = True
                else:
                    print(f"⚠️ Error ThingSpeak: {res.status_code}")
                res.close()
            except Exception as e:
                print("❌ Error de red al enviar:", e)
        else:
            print("⚠️ Sin conexión WiFi. Se guardará solo en local.")

        # 3. GUARDAR EN CSV (Siempre, haya internet o no)
        # ------------------------------------------------
        guardar_datos_csv(ph_valor, orp_valor, od_porcentaje, enviado_ok)

        # 4. ESPERA PARA SIGUIENTE CICLO
        # ------------------------------------------------
        print(f"Durmiendo {TIEMPO_ENTRE_MEDICIONES} segundos...")
        time.sleep(TIEMPO_ENTRE_MEDICIONES)

    except Exception as e:
        print("❌ ERROR CRÍTICO EN EL BUCLE:", e)
        print("Reiniciando ciclo en 10 segundos...")
        time.sleep(10)