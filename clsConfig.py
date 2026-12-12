import time
import yaml
import requests
from datetime import datetime
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from pywinauto.timings import wait_until
import win32gui
from clsEstandar import clsEstandar
from log import log

class clsConfig(clsEstandar):
    def __init__(self):
        super().__init__()

        with open(r"C:\ROBOT\CONFIG\config.yaml", "r", encoding="utf-8") as f:
            self.aDataConfig = yaml.safe_load(f)

        self.wRutaAPI = self.aDataConfig["api"]["ruta"].strip()
        self.wCopiaCC = self.aDataConfig["api"].get("copiarCorreo", "").strip()
        bots_cfg = self.aDataConfig.get("bots", {})
        self.wParaCorreo = bots_cfg.get("botImportadorCuentasxPagar", {}).get("paraCorreo").strip()

        self.wRutafile = self.aDataConfig["nisira"]["rutafile"].strip()

        self.dir = self.aDataConfig["nisira"]["dir"].strip()
        self.wRuta = self.aDataConfig["nisira"]["ruta"].strip()
        self.wUsuario = self.aDataConfig["nisira"]["user"].strip()
        self.wClave = self.aDataConfig["nisira"]["pwd"].strip()

    # ============================================================
    # API
    # ============================================================
    def fnExecutarAPI_GET(self, pNombreApi, pFuncionApi, pDataGet={}):
        return requests.get(
            url=(self.wRutaAPI + pNombreApi + "/" + pFuncionApi),
            params=pDataGet,
        ).json()

    def fnExecutarAPI_POST(self, pNombreApi, pFuncionApi, pDataPost):
        return requests.post(
            url=(self.wRutaAPI + pNombreApi + "/" + pFuncionApi),
            json=pDataPost,
            headers={"Accept": "*/*", "Content-Type": "application/json"},
        ).json()

    def fnEnviarCorreoSkyros(self, pAsunto, pMensajePrincipal, pAccionRequerida):
        jsonCorreo = {
            "to": self.wParaCorreo,
            "cc": self.wCopiaCC,
            "ccoo": "",
            "asunto": pAsunto,
            "tituloHeader": pAsunto,
            "mensajePrincipal": pMensajePrincipal,
            "accionRequerida": pAccionRequerida,
            "detalleTecnico": "",
            "tipoNotificacion": "WARNING",
            "base64": None,
            "nroRecibo": None,
            "nroRuc": None,
            "nroSolicitud": None,
            "nroExpediente": None,
            "fechaDoc": None,
            "fechaPago": None,
            "usuario": None,
            "contrasenia": None,
        }
        rptaCorreo = self.fnExecutarAPI_POST("Correo", "SendEmail", jsonCorreo)
        return log.info(rptaCorreo["message"])

    def upd_estado_bot(self, pNombreBot, estado, info):
        try:
            wfecha = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
            request = {
                "bot": pNombreBot,
                "estado": estado,
                "fecha": wfecha,
                "info": info,
            }
            return self.fnExecutarAPI_POST("Vuce", "SetExecutionBot", request)
        except Exception as e:
            log.error(f"Error actualizando estado del bot: {str(e)}")
            return {"status": False, "message": str(e)}

    def fnActualizarEstadoImportador(self, pIntCod, objCantXlsx, pEstado):
        try:
            for data in objCantXlsx["SOLICITUD"]:
                fnJsonEstado = {
                    "item": data,
                    "estado": pEstado,
                    "ordenServicio": "",
                    "serie": 0,
                    "monto": 0,
                    "saldo": 0,
                    "usuario": 1,
                    "fecha": None,
                    "planta": "",
                    "cultivo": "",
                }
                rptaEstado = self.fnExecutarAPI_POST("Vuce", f"updEstadoPagosOS/{pIntCod}", fnJsonEstado)
                log.info(f"Se actualizo correctamente - {rptaEstado['message']}")
            log.info("Se actualizo el estado exitosamente")
        except Exception as e:
            log.error("ERROR: " + str(e))

    def fnActualizarSaldoOS(self, pOS="", pItem=0, pMonto=0, pSaldo=0, pPlanta="", pCultivo=""):
        jsonSaldo = {
            "serie": 0,
            "ordenServicio": pOS,
            "item": pItem,
            "monto": pMonto,
            "saldo": pSaldo,
            "planta": pPlanta,
            "cultivo": pCultivo,
            "usuario": 1,
            "estado": "",
            "fecha": None,
        }
        rptaEstado = self.fnExecutarAPI_POST("Vuce", "updEstadoPagosOS/1", jsonSaldo)
        return log.info(rptaEstado["message"])
    