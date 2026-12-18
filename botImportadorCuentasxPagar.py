import time
import warnings
from datetime import datetime, timedelta
from clsImportador import clsImportador
from log import log
warnings.filterwarnings("ignore", message="32-bit application should be automated using 32-bit Python*")

def fnValidarSaldo(oClase, winADR, objOS):
    try:
        oClase.fnModuloCompras(winADR)
        hoy = datetime.today()
        wFechaDesde = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime("%d/%m/%Y")
        wFechaHasta = hoy.strftime("%d/%m/%Y")

        winADR_uia, _ = oClase.fnValidarNisiraAbiertoCompras(wFechaDesde, wFechaHasta)
        filtroAplicado = oClase.fnBuscarOrdenServicio(winADR_uia, objOS["OS"])
        if not filtroAplicado:
            log.info("No se pudo aplicar el filtro")
            return False

        ventanaAbierta = False
        log.info(f"Abriendo orden de servicio {objOS['OS']}")
        for intento in range(1, 4):
            winADR_uia.type_keys("^~")
            try:
                winOrden = winADR_uia.child_window(title="Edición de Orden de Servicios - edt_ordenservicios", control_type="Window").wrapper_object()
                if bool(winOrden.is_visible()) and winOrden.is_enabled():
                    log.info("La ventana está visible y habilitada")
                winOrden.set_focus()
                ventanaAbierta = True
                break
            except Exception:
                log.error(f"Intento {intento}/3 para abrir {objOS['OS']}")
            finally:
                time.sleep(1)

        if ventanaAbierta:
            try:
                winOrden = oClase.fnMaximizarVentana(winOrden)
                log.info(f"Se abrió la ventana de orden de servicio {objOS['OS']}")
                log.info(f"Obteniendo los detalles de la fila {objOS['OS']}")
                objFilasDet = oClase.fnRetornarFilasDetalle(winOrden)
                pChrItem = objFilasDet[-1][0]
                time.sleep(5)

                controlEstado = oClase.fnObtenerEstadoDocumento(winOrden)
                if not controlEstado.is_visible() or not controlEstado.is_enabled():
                    raise Exception("El campo Estado no está disponible.")

                r = controlEstado.rectangle()
                controlEstado.click_input(coords=(r.width() // 2, r.height() // 2))
                time.sleep(2)

                winSeguimiento = winADR_uia.child_window(title_re=r".*Seguimiento de la Orden de Servicio.*", control_type="Window")
                winSeguimiento.wait("exists visible enabled ready", timeout=50)
                winSeguimiento.set_focus()

                wSaldoNisira = float(oClase.fnRetornarSaldo(winSeguimiento, "Saldo") or 0)
                wMontoUsado = float(oClase.fnRetornarSaldo(winSeguimiento, "Total O/Serv.") or 0)
                wMontoImportar = float(objOS["total"] or 0)
                pMontoTotal = wSaldoNisira + wMontoUsado

                log.info(f"OS: {objOS['OS']} | Total: {pMontoTotal} | Usado: {wMontoUsado} | Saldo: {wSaldoNisira} | Importar: {wMontoImportar}")
                oClase.fnActualizarSaldoOS(objOS["OS"], pChrItem, pMontoTotal, wSaldoNisira, objOS["PLANTA"], objOS["CULTIVO"])

                log.info("Se esta asignando un monto de 20000 para pruebas de importación...")

                if wSaldoNisira >= wMontoImportar and wSaldoNisira >= float(objOS["SALDO_USUARIO"]):
                    log.info(f"Saldo de la orden de servicio {objOS['OS']}: {wSaldoNisira} se puede seguir importando")
                    return True
                else:
                    pAsunto = "MONITOREO NISIRA - SALDO INSUFICIENTE"
                    pMensaje = f"La Orden de Servicio {objOS['OS']} tiene un Saldo disponible {wSaldoNisira} y el Monto a importar {wMontoImportar}"
                    pAccionRequerida = "Aumentar el saldo o crear otra Orden de Servicio"
                    oClase.fnEnviarCorreoSkyros(pAsunto, pMensaje, pAccionRequerida)
                    return False
            except Exception as e:
                log.error(e)
                return False
        else:
            log.info("Ventana no esta abierta")
            return False
    except Exception as e:
        log.error(e)
        return False
    finally:
        log.info("Saldo consultado")
        oClase.fnCerrarEdicionOrdenServicio()

def fnValidarSaldoFinal(oClase, winADR, objOS):
    try:
        oClase.fnModuloCompras(winADR)
        hoy = datetime.today()
        wFechaDesde = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime("%d/%m/%Y")
        wFechaHasta = hoy.strftime("%d/%m/%Y")

        winADR_uia, _ = oClase.fnValidarNisiraAbiertoCompras(wFechaDesde, wFechaHasta)
        filtroAplicado = oClase.fnBuscarOrdenServicio(winADR_uia, objOS["OS"])
        if not filtroAplicado:
            log.info("No se pudo aplicar el filtro")
            return False

        ventanaAbierta = False
        log.info(f"Abriendo orden de servicio {objOS['OS']}")
        for intento in range(1, 4):
            winADR_uia.type_keys("^~")
            try:
                winOrden = winADR_uia.child_window(title="Edición de Orden de Servicios - edt_ordenservicios", control_type="Window").wrapper_object()
                if bool(winOrden.is_visible()) and winOrden.is_enabled():
                    log.info("La ventana está visible y habilitada")
                winOrden.set_focus()
                ventanaAbierta = True
                break
            except Exception:
                log.error(f"Intento {intento}/3 para abrir {objOS['OS']}")
            finally:
                time.sleep(1)

        if ventanaAbierta:
            try:
                winOrden = oClase.fnMaximizarVentana(winOrden)
                log.info(f"Se abrió la ventana de orden de servicio {objOS['OS']}")
                log.info(f"Obteniendo los detalles de la fila {objOS['OS']}")
                objFilasDet = oClase.fnRetornarFilasDetalle(winOrden)
                pChrItem = objFilasDet[-1][0]
                time.sleep(1)

                controlEstado = oClase.fnObtenerEstadoDocumento(winOrden)
                if not controlEstado.is_visible() or not controlEstado.is_enabled():
                    raise Exception("El campo Estado no está disponible.")

                r = controlEstado.rectangle()
                controlEstado.click_input(coords=(r.width() // 2, r.height() // 2))
                time.sleep(2)

                winSeguimiento = winADR_uia.child_window(title_re=r".*Seguimiento de la Orden de Servicio.*", control_type="Window")
                winSeguimiento.wait("exists visible enabled ready", timeout=50)
                winSeguimiento.set_focus()

                wSaldoNisira = float(oClase.fnRetornarSaldo(winSeguimiento, "Saldo") or 0)
                wMontoUsado = float(oClase.fnRetornarSaldo(winSeguimiento, "Total O/Serv.") or 0)
                pMontoTotal = wSaldoNisira + wMontoUsado

                log.info(f"OS: {objOS['OS']} | Total: {pMontoTotal} | Usado: {wMontoUsado} | Saldo: {wSaldoNisira} ")
                oClase.fnActualizarSaldoOS(objOS["OS"], pChrItem, pMontoTotal, wSaldoNisira, objOS["PLANTA"], objOS["CULTIVO"])
                return True
            except Exception as e:
                log.error(e)
                return False
        else:
            log.info("Ventana no esta abierta")
            return False
    except Exception as e:
        log.error(e)
        return False
    finally:
        log.info("Saldo consultado")
        oClase.fnCerrarEdicionOrdenServicio()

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

                bSaldoValido = fnValidarSaldo(oClase, winADR, objCantXlsx)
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

                if cantidadProcesada != 0:
                    log.info("Se actualizará el estado [Cuentas Por Pagar] a FINALIZADO...")
                    oClase.fnActualizarEstadoImportador(2, objCantXlsx, "F")
                    oClase.fnCerrarImportarMovimientos()
                    fnValidarSaldoFinal(oClase, winADR, objCantXlsx)
                else:
                    log.info("Hubo un error...! Se actualizará el estado [Cuentas Por Pagar] a ERROR...")
                    oClase.fnActualizarEstadoImportador(2, objCantXlsx, "E")
                    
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
        oClase.fnLimpiarCarpeta()
        oClase.upd_estado_bot("Impo_cuentas_por_pagar", "FINALIZADO", f"Proceso finalizado. Registros procesados: {procesados}")
        log.info(f"Proceso finalizado. Total de registros procesados: {procesados}")

if __name__ == "__main__":
    fnValidandoRegistro( clsImportador() )
    fnProcesoGeneralCuentasxPagar(clsImportador())