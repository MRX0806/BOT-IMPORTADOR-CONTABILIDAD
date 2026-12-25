import time
import os
import warnings
from datetime import datetime
from datetime import timedelta
from clsImportador import clsImportador
from log import log
warnings.filterwarnings("ignore", message="32-bit application should be automated using 32-bit Python*")

def fnValidandoRegistro( oClase ):
    try:
        log.info("Consultando lotes pendientes...")
        objListado = oClase.fnExecutarAPI_GET("Vuce", "GetDataImportador")
        listXlsx = objListado.get("lotesDiccionario") or {}

        if not listXlsx:
            log.info("No existen archivos de importación para procesar.")
            return

        log.info("Validando que los registros bancarios no existan...")
        winADR = oClase.fnAbrirAplication()
        
        hoy = datetime.today()
        wFechaDesde = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime("%d/%m/%Y")
        wFechaHasta = hoy.strftime("%d/%m/%Y")
        log.info(f"Buscando documentos registrados: {wFechaDesde} - {wFechaHasta}")
        winProxPagar = oClase.fnModuloProvisionesDocumentosPagar(winADR)

        for nombreFormato, lstRegistros in listXlsx.items():
            objCantXlsx = oClase.fnAgruparAnioMes(lstRegistros)
            oClase.fnIngresarFechasBusqueda(winProxPagar, wFechaDesde, wFechaHasta)

            if oClase.fnBuscarSiExisteDocumento(winProxPagar, objCantXlsx):
                log.info(f"El archivo {nombreFormato} ya tiene documentos registrados.")
    except Exception as e:
        log.error(f"Error validando documentos registrados: {str(e)}")
    finally:
        oClase.fnCerrarModuloProvisionesDocumentosPagar()

def fnProcesoGeneralCuentasxPagar(oClase):
    cerrarNisira = False
    procesados = 0
    objCantXlsx = None

    try:
        log.info("Actualizando listado de archivos pendientes...")
        objListado = oClase.fnExecutarAPI_GET("Vuce", "GetDataImportador")
        listXlsx = objListado.get("lotesDiccionario") or {}

        if not listXlsx:
            log.info("No existen archivos de importación para procesar.")
            return

        winADR = oClase.fnAbrirAplication()
        cerrarNisira = True

        log.info("Activando el proceso para el modulo - CUENTASPORPAGAR")
        oClase.upd_estado_bot("Impo_cuentas_por_pagar", "EN EJECUCION", "El bot se encuentra en ejecucion.")

        for nombreFormato, lstRegistros in listXlsx.items():
            try:
                log.info(f"Procesando archivo: {nombreFormato}")
                objCantXlsx = oClase.fnAgruparAnioMes(lstRegistros)

                nombreXlsx = nombreFormato.split("_")
                pAnioXlsx, pMesXlsx = nombreXlsx[-5], int(nombreXlsx[-4])

                bSaldoValido = oClase.fnValidarSaldo( winADR, objCantXlsx )
                if not bSaldoValido:
                    log.info("Hubo un error...! Se actualizará el estado [Cuentas Por Pagar]")
                    oClase.fnActualizarEstadoImportador(2, objCantXlsx, "E")
                    continue

                objXlsx = oClase.fnExecutarAPI_GET("Vuce", "GetFormatoImportadorExcel").get("files")
                b64 = [item for item in objXlsx if item["fileName"].replace('.xlsx', '') in nombreFormato]
                xlsx = oClase.fnConvertidorBase64(b64)[0]['ruta']

                oClase.fnCambiarPeriodo(winADR, pAnioXlsx, pMesXlsx)
                cantidadProcesada = oClase.fnImportarExcel(winADR, xlsx, objCantXlsx)
                procesados += cantidadProcesada

                wFechaHoraDoc = datetime.now().strftime("%d%m%Y%H%M%S")
                pNombreNuevo = nombreFormato + '_CONTABILIDAD_' +wFechaHoraDoc + '.xlsx'
                oClase.fnRenombrarArchivo( xlsx, pNombreNuevo )

                if cantidadProcesada != 0:
                    log.info("Se actualizará el estado [Cuentas Por Pagar] a FINALIZADO...")
                    oClase.fnActualizarEstadoImportador(2, objCantXlsx, "F")
                    oClase.fnMoverArchivo( pNombreNuevo )
                    oClase.fnCerrarImportarMovimientos()
                    oClase.fnValidarSaldoFinal( winADR, objCantXlsx )
                else:
                    log.info("Hubo un error...! Se actualizará el estado [Cuentas Por Pagar] a ERROR...")
                    oClase.fnActualizarEstadoImportador(2, objCantXlsx, "E")
                    oClase.fnMoverArchivo( pNombreNuevo, 'ERRADOS' )
            except Exception as e:
                log.warning(f"Ocurrió un error procesando el archivo {nombreFormato}: {str(e)}")
                if objCantXlsx:
                    oClase.fnActualizarEstadoImportador(2, objCantXlsx, "E")
            finally:
                log.info("Cerrando modulo...")
                oClase.fnCerrarImportarMovimientos()
    
    except Exception as e:
        log.error("ERROR: " + str(e))
        if cerrarNisira:
            oClase.fnCerrarNisiraForzado()
    finally:
        oClase.upd_estado_bot("Impo_cuentas_por_pagar", "FINALIZADO", f"Proceso finalizado. Registros procesados: {procesados}")
        log.info(f"Proceso finalizado. Total de registros procesados: {procesados}")

if __name__ == "__main__":
    #fnValidandoRegistro( clsImportador() )
    fnProcesoGeneralCuentasxPagar(clsImportador())