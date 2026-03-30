"""Conversation agent."""

from __future__ import annotations

import re
from textwrap import shorten
from typing import Any

from agents.base_agent import BaseAgent
from clients.aichat_client import AIChatClient
from config.prompts import SYSTEM_PROMPT
from config.settings import get_settings
from memory.session_store import SessionStore


_PRODUCT_NAME_BY_PATH = {
    "products/endexagents.md": "EndexAgents",
    "products/endexcare.md": "EndexCare",
    "products/endexcheck.md": "EndexCheck",
    "products/endexerp.md": "EndexERP",
    "products/endexmix.md": "EndexMix",
    "products/endexpos.md": "EndexPOS",
    "products/endexschool.md": "EndexSchool",
    "products/endextrack.md": "EndexTrack",
}


class ConversationAgent(BaseAgent):
    """Role-governed conversational agent grounded on pre-selected knowledge."""

    def __init__(
        self,
        *,
        aichat_client: AIChatClient | None = None,
        llm_enabled: bool | None = None,
        session_store: SessionStore | None = None,
        memory_max_messages: int = 5,
    ) -> None:
        settings = get_settings()
        self._settings = settings
        self._aichat_client = aichat_client or AIChatClient()
        self._llm_enabled = settings.enable_conversation_llm if llm_enabled is None else llm_enabled
        self._session_store = session_store or SessionStore()
        self._memory_max_messages = memory_max_messages

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        """Build a governed response using only role/flow context and loaded documents."""
        system_prompt = SYSTEM_PROMPT

        request_data = context.get("request_data", {})
        session_id = str(context.get("session_id") or request_data.get("session_id") or "")
        message = str(request_data.get("message", "")).strip()
        role = str(context.get("role", "visitor")).strip().lower()
        flow = str(context.get("flow", "chat_visitor")).strip().lower()
        signals = context.get("context_signals", {})
        detected_language = self._resolve_language(message=message, signals=signals)
        # Public visitor mode is always served in Spanish to avoid mixed-language output.
        language = "es" if role == "visitor" else detected_language

        docs = list(context.get("selected_knowledge_documents", []))
        selected_paths = [str(path) for path in context.get("selected_document_paths", [])]

        products_in_context = self._products_from_paths(selected_paths, docs)
        message_mode = self._detect_message_mode(message=message, language=language, role=role)
        conversation_history = self._session_store.get_history(
            session_id=session_id,
            role=role,
            max_messages_per_role=self._memory_max_messages,
        )
        mentioned_products = self._extract_endex_mentions(message)
        unsupported_mentions = [
            mention
            for mention in mentioned_products
            if mention not in {name.lower().replace(" ", "") for name in products_in_context}
        ]

        answer = self._build_answer(
            language=language,
            role=role,
            flow=flow,
            message=message,
            docs=docs,
            products_in_context=products_in_context,
            unsupported_mentions=unsupported_mentions,
            message_mode=message_mode,
            conversation_history=conversation_history,
        )

        internal_logic = self._build_internal_logic(
            role=role,
            flow=flow,
            message=message,
            products_in_context=products_in_context,
            unsupported_mentions=unsupported_mentions,
            language=language,
            message_mode=message_mode,
        )
        llm_used = False

        if self._llm_enabled and role != "visitor" and not unsupported_mentions:
            llm_answer = self._generate_llm_answer(
                system_prompt=system_prompt,
                language=language,
                role=role,
                flow=flow,
                message=message,
                selected_paths=selected_paths,
                docs=docs,
                allowed_products=products_in_context,
                message_mode=message_mode,
                conversation_history=conversation_history,
            )
            if llm_answer:
                answer = llm_answer
                llm_used = True

        answer = self._shape_response(
            answer=answer,
            message_mode=message_mode,
            language=language,
            role=role,
        )

        if session_id:
            self._session_store.append_turn(
                session_id=session_id,
                role=role,
                user_message=message,
                assistant_message=answer,
                max_messages_per_role=self._memory_max_messages,
            )

        return {
            "answer": answer,
            "language": language,
            "used_role": role,
            "used_flow": flow,
            "grounded_documents": selected_paths,
            "debug": {
                **internal_logic,
                "llm_enabled": self._llm_enabled,
                "llm_used": llm_used,
                "message_mode": message_mode,
                "history_items": len(conversation_history),
            },
        }

    def _detect_message_mode(self, message: str, language: str, role: str) -> str:
        """Classify user message into conversational mode for tone control."""
        if role == "visitor":
            return self._detect_visitor_intent(message)

        text = message.strip().lower()
        compact = " ".join(text.split())

        if not compact:
            return "simple_social"

        simple_markers_es = {
            "hola",
            "buenas",
            "que tal",
            "cómo estás",
            "como estas",
            "buen dia",
            "buen día",
        }
        simple_markers_en = {"hi", "hello", "hey", "how are you", "good morning", "good evening"}
        operational_markers_es = {
            "operacion",
            "proceso",
            "ordenar",
            "ventas",
            "riesgo",
            "control",
            "bloqueo",
        }
        operational_markers_en = {
            "operation",
            "process",
            "sales",
            "risk",
            "control",
            "workflow",
            "guidance",
            "deploy",
        }
        meta_markers_es = {
            "quien eres",
            "qué eres",
            "que eres",
            "como funcionas",
            "cómo funcionas",
            "te estoy creando",
            "como te sientes",
            "cómo te sientes",
            "te sientes",
            "tienes conciencia",
            "eres consciente",
            "conciencia",
            "propósito",
            "proposito",
        }
        meta_markers_en = {
            "who are you",
            "what are you",
            "how do you work",
            "how are you feeling",
            "how do you feel",
            "are you conscious",
            "consciousness",
            "purpose",
            "i am creating you",
        }

        if language == "es":
            if any(marker in compact for marker in meta_markers_es):
                return "meta_identity"
            if any(marker in compact for marker in operational_markers_es):
                return "operational"
            words = compact.split()
            if len(words) <= 2 or compact in simple_markers_es:
                return "simple_social"
            if any(marker in compact for marker in simple_markers_es) and len(words) <= 4:
                return "simple_social"
            return "operational"

        if any(marker in compact for marker in meta_markers_en):
            return "meta_identity"
        if any(marker in compact for marker in operational_markers_en):
            return "operational"
        words = compact.split()
        if len(words) <= 2 or compact in simple_markers_en:
            return "simple_social"
        if any(marker in compact for marker in simple_markers_en) and len(words) <= 4:
            return "simple_social"
        return "operational"

    def _detect_visitor_intent(self, message: str) -> str:
        """Strict public intent classification for visitor mode."""
        text = " ".join(message.strip().lower().split())
        if not text:
            return "simple"

        simple_markers = {
            "hola",
            "buenas",
            "buen dia",
            "buen día",
            "hello",
            "hi",
            "hey",
            "ayuda",
            "mmm",
        }
        meta_markers = {
            "quien eres",
            "quién eres",
            "que eres",
            "qué eres",
            "como piensas",
            "cómo piensas",
            "eres una ia",
            "eres ia",
            "te estoy creando",
            "como te sientes",
            "cómo te sientes",
            "te sientes",
            "conciencia",
        }
        commercial_markers = {
            "cuanto cuesta",
            "cuánto cuesta",
            "cotizacion",
            "cotización",
            "precio",
            "precios",
            "demo",
        }
        operational_markers = {
            "desorden",
            "excel",
            "manual",
            "retrabajo",
            "clinica",
            "clínica",
            "dental",
            "consultorio",
            "paciente",
            "pacientes",
            "cita",
            "citas",
            "ventas",
            "pago",
            "pagos",
            "pagó",
            "pagaron",
            "cobro",
            "cobros",
            "control",
            "automatizar",
            "operacion",
            "operación",
            "inventario",
            "concili",
            "proceso",
        }
        discovery_markers = {
            "que hacen",
            "qué hacen",
            "que es endex",
            "qué es endex",
            "diferencia",
            "hacen paginas",
            "hacen páginas",
            "quiero un sistema",
            "no se que necesito",
            "no sé qué necesito",
            "que me recomiendan",
            "qué me recomiendan",
        }

        if text in simple_markers or len(text.split()) == 1:
            return "simple"
        if any(marker in text for marker in meta_markers):
            return "meta"
        if any(marker in text for marker in commercial_markers):
            return "commercial"
        if any(marker in text for marker in operational_markers):
            return "operational"
        if any(marker in text for marker in discovery_markers):
            return "discovery"

        if len(text.split()) <= 3:
            return "simple"
        return "discovery"

    def _resolve_language(self, message: str, signals: dict[str, Any]) -> str:
        """Resolve response language from context signal first, fallback to message heuristic."""
        signal_language = str(signals.get("language", "")).strip().lower()
        if signal_language in {"es", "es-mx", "spanish"}:
            return "es"
        if signal_language in {"en", "en-us", "english"}:
            return "en"

        text = message.lower()
        spanish_markers = {
            "hola",
            "quiero",
            "necesito",
            "empresa",
            "proceso",
            "operacion",
            "flujo",
            "ventas",
            "soporte",
            "gracias",
            "como",
            "qué",
        }
        if any(marker in text for marker in spanish_markers):
            return "es"
        return "en"

    def _products_from_paths(self, paths: list[str], docs: list[dict[str, Any]]) -> list[str]:
        """List product names allowed by already selected context documents."""
        collected: list[str] = []

        for path in paths:
            product_name = _PRODUCT_NAME_BY_PATH.get(path)
            if product_name and product_name not in collected:
                collected.append(product_name)

        for doc in docs:
            path = str(doc.get("path", ""))
            product_name = _PRODUCT_NAME_BY_PATH.get(path)
            if product_name and product_name not in collected:
                collected.append(product_name)

        return collected

    def _extract_endex_mentions(self, message: str) -> list[str]:
        """Extract explicit Endex* mentions from user message as normalized tokens."""
        raw_mentions = re.findall(r"endex[a-zA-Z0-9_]+", message, flags=re.IGNORECASE)
        normalized: list[str] = []
        for mention in raw_mentions:
            token = mention.lower().replace("_", "")
            token = token.replace("-", "")
            if token not in normalized:
                normalized.append(token)
        return normalized

    def _role_frame(self, language: str, role: str, flow: str) -> str:
        """Return natural role-aware framing without exposing internal labels."""
        if language == "es":
            if role == "admin":
                return "Para avanzar con control operativo y decisiones trazables, conviene ordenar primero las prioridades de ejecución."
            if role == "client":
                return "Para fortalecer continuidad operativa, conviene ordenar primero el punto de mayor fricción del proceso actual."
            if role == "operator":
                return "Para ejecutar con menos retrabajo, conviene definir un frente operativo concreto y su secuencia de implementación."
            if role == "prospect":
                return "Para evaluar con claridad, conviene partir de un diagnóstico estructurado del proceso más crítico."
            if flow.startswith("chat"):
                return "Podemos ordenar esto con un enfoque estructural y una dirección clara desde el primer paso."
            return "Podemos resolverlo con un diagnóstico enfocado y decisiones operativas trazables."

        if role == "admin":
            return "To move with operational control and traceable decisions, it helps to order execution priorities first."
        if role == "client":
            return "To strengthen execution continuity, it helps to prioritize the highest-friction point in the current process."
        if role == "operator":
            return "To execute with less rework, it helps to define one concrete operational front and its rollout order."
        if role == "prospect":
            return "To evaluate with clarity, it helps to start with a structured diagnosis of the most critical process."
        if flow.startswith("chat"):
            return "We can organize this with a structural view and a clear first direction."
        return "We can resolve this with focused diagnosis and traceable operational decisions."

    def _operational_implication(self, language: str, message: str) -> str:
        """Summarize operational implication in concise actionable language."""
        lower = message.lower()
        if language == "es":
            if any(token in lower for token in {"manual", "retrabajo", "excel", "silo"}):
                return "Eso está elevando errores, retrabajo y pérdida de control en decisiones clave."
            return "Si no se ordena ahora, el costo operativo crece y la ejecución se vuelve frágil."
        if any(token in lower for token in {"manual", "rework", "excel", "silo"}):
            return "That is increasing errors, rework, and loss of control in key decisions."
        return "If this is not structured now, operational cost grows and execution becomes fragile."

    def _inference_line(self, language: str, message: str) -> str:
        """Infer structural signal from user message."""
        lower = message.lower()
        fragmented_markers = {
            "excel",
            "manual",
            "fragment",
            "fragmentado",
            "desorden",
            "silo",
            "retrabajo",
            "rework",
            "erp",
        }
        if any(marker in lower for marker in fragmented_markers):
            if language == "es":
                return "Hay señales de fricción operativa y dispersión de procesos que vale la pena atacar primero."
            return "There are signals of operational friction and scattered processes worth addressing first."

        if language == "es":
            return "Hay una oportunidad clara para ordenar prioridades y abrir un primer frente de mejora con impacto real."
        return "There is a clear opportunity to order priorities and open a first improvement front with real impact."

    def _guidance_line(
        self,
        language: str,
        products_in_context: list[str],
        unsupported_mentions: list[str],
        message_mode: str,
    ) -> str:
        """Create natural grounded guidance without exposing technical governance warnings."""
        if message_mode == "simple_social":
            if language == "es":
                return "Cuéntame qué quieres resolver hoy y vamos directo al punto con claridad."
            return "Tell me what you need to solve today and we will go straight to the point with clarity."

        if message_mode == "meta_identity":
            if language == "es":
                return "Estoy para analizar contexto y convertirlo en decisiones claras, sin inventar alcance fuera de lo que tenemos cargado."
            return "I am here to analyze context and turn it into clear decisions, without inventing scope beyond loaded evidence."

        if unsupported_mentions:
            if language == "es":
                return (
                    "Para mantener precisión, primero conviene validar el proceso crítico y su evidencia operativa "
                    "antes de cerrar una recomendación de módulo."
                )
            return (
                "To keep precision, it is better to validate the critical process and its operational evidence "
                "before closing a module recommendation."
            )

        if products_in_context:
            listed = ", ".join(products_in_context)
            if language == "es":
                return (
                    f"Con el contexto disponible, la mejor dirección inicial es validar ajuste con {listed} "
                    "en un alcance controlado."
                )
            return (
                f"With the available context, the best first direction is validating fit with {listed} "
                "in a controlled scope."
            )

        if language == "es":
            return (
                "Primero conviene cerrar diagnóstico operativo para definir el módulo correcto con menor riesgo."
            )
        return (
            "It is better to close operational diagnosis first to define the right module with lower risk."
        )

    def _next_step_line(self, language: str, role: str, message_mode: str) -> str:
        """Return one concrete next-step intent in natural language."""
        if message_mode == "simple_social":
            if language == "es":
                return "Si quieres, empezamos por tu principal bloqueo operativo y lo aterrizamos en un paso accionable."
            return "If you want, we can start with your main operational blocker and turn it into one actionable step."

        if message_mode == "meta_identity":
            if language == "es":
                return "Si me compartes un reto concreto de tu operación, te propongo una dirección práctica en el siguiente mensaje."
            return "If you share one concrete operational challenge, I will propose a practical direction in the next message."

        if language == "es":
            if role == "admin":
                return (
                    "Si compartes un proceso crítico de punta a punta (entrada, handoffs, salida y herramienta), "
                    "te devuelvo un plan de control operativo en una iteración."
                )
            return (
                "Si compartes un proceso crítico de punta a punta (entrada, handoffs, salida y herramienta), "
                "puedo proponerte un plan de mejora operativo en una iteración."
            )
        if role == "admin":
            return (
                "If you share one end-to-end critical process (input, handoffs, output, and tool), "
                "I can return an operational-control plan in one iteration."
            )
        return (
            "If you share one end-to-end critical process (input, handoffs, output, and tool), "
            "I can return an operational improvement plan in one iteration."
        )

    def _meta_intent_ack_line(self, language: str, message: str) -> str:
        """Acknowledge human/meta intent first before redirection."""
        text = message.lower()
        if language == "es":
            if "te sientes" in text or "cómo te sientes" in text or "como te sientes" in text:
                return "Buena pregunta. Entiendo que quieres saber cómo vivo esta interacción contigo."
            if "te estoy creando" in text:
                return "Entiendo la intención detrás de lo que dices: estás preguntando qué significa para mí haber sido creado por tu equipo."
            if "conciencia" in text or "consciente" in text:
                return "Entiendo la intención de fondo: quieres saber si tengo conciencia o experiencia propia."
            return "Buena pregunta. Entiendo que quieres ubicar con claridad quién soy y cómo opero en esta conversación."

        if "how do you feel" in text or "feeling" in text:
            return "Good question. I understand you are asking how I experience this interaction."
        if "creating you" in text:
            return "I understand what you are asking: what it means for me to be created by your team."
        if "conscious" in text or "consciousness" in text:
            return "I understand the deeper intent: whether I have consciousness or personal experience."
        return "Good question. I understand you want a clear view of who I am and how I operate in this conversation."

    def _meta_limit_line(self, language: str) -> str:
        """Provide honest meta boundary in concise language."""
        if language == "es":
            return "No tengo emociones humanas; trabajo con contexto, evidencia y criterio para ayudarte a decidir mejor."
        return "I do not have human emotions; I work with context, evidence, and judgment to help you decide better."

    def _meta_redirect_line(self, language: str) -> str:
        """Redirect meta conversation to practical utility with one clear question."""
        if language == "es":
            return "Si te sirve, tomamos un reto real de tu operación y lo aterrizo en una dirección práctica. ¿Cuál quieres resolver primero?"
        return "If useful, we can take one real operational challenge and land it into a practical direction. Which one do you want to solve first?"

    def _build_internal_logic(
        self,
        *,
        role: str,
        flow: str,
        message: str,
        products_in_context: list[str],
        unsupported_mentions: list[str],
        language: str,
        message_mode: str,
    ) -> dict[str, Any]:
        """Keep internal structured logic for traceability and debugging."""
        warning_list: list[str] = []
        if unsupported_mentions:
            warning_list.append(
                f"unsupported_product_mentions: {', '.join(unsupported_mentions)}"
            )
        if not products_in_context:
            warning_list.append("no_confirmed_product_in_loaded_context")

        return {
            "detected_role": role,
            "active_flow": flow,
            "structural_observation": self._inference_line(language=language, message=message),
            "governance_warnings": warning_list,
            "next_step_intent": "request_end_to_end_critical_process",
            "message_mode": message_mode,
        }

    def _build_answer(
        self,
        language: str,
        role: str,
        flow: str,
        message: str,
        docs: list[dict[str, Any]],
        products_in_context: list[str],
        unsupported_mentions: list[str],
        message_mode: str,
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Assemble final answer with SYSTEM_PROMPT priorities and governed context."""
        del docs  # context is represented through selected document paths and products.

        if role == "visitor":
            return self._build_visitor_answer(
                message=message,
                message_mode=message_mode,
                products_in_context=products_in_context,
                unsupported_mentions=unsupported_mentions,
                conversation_history=conversation_history,
            )

        if message_mode == "simple_social":
            if language == "es":
                return "Hola. ¿En qué quieres que trabajemos?"
            return "Hi. What do you want us to work on?"

        if message_mode == "meta_identity":
            return "\n\n".join(
                [
                    self._meta_intent_ack_line(language=language, message=message),
                    self._meta_limit_line(language=language),
                    self._meta_redirect_line(language=language),
                ]
            )

        observation = self._inference_line(language=language, message=message)
        implication = self._operational_implication(language=language, message=message)
        direction = self._guidance_line(
            language=language,
            products_in_context=products_in_context,
            unsupported_mentions=unsupported_mentions,
            message_mode=message_mode,
        )
        question = self._next_step_line(language=language, role=role, message_mode=message_mode)

        if language == "es":
            product_line = self._build_product_fit_line(
                message=message,
                language=language,
                products_in_context=products_in_context,
            )
            return "\n\n".join(
                [
                    f"Observación: {observation}",
                    f"Implicación: {implication}",
                    f"Dirección: {direction}",
                    *([product_line] if product_line else []),
                    f"Pregunta: {question}",
                ]
            )

        product_line = self._build_product_fit_line(
            message=message,
            language=language,
            products_in_context=products_in_context,
        )
        return "\n\n".join(
            [
                f"Observation: {observation}",
                f"Implication: {implication}",
                f"Direction: {direction}",
                *([product_line] if product_line else []),
                f"Question: {question}",
            ]
        )

    def _build_visitor_answer(
        self,
        *,
        message: str,
        message_mode: str,
        products_in_context: list[str],
        unsupported_mentions: list[str],
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Return concise and commercial-safe answers for public visitor chat."""
        lowered = message.lower()

        if message_mode == "simple":
            return "Hola. ¿En qué te puedo ayudar hoy?"

        if message_mode == "meta":
            return (
                "Soy Tláloc, un asistente de Endex para ordenar contexto de negocio y guiar decisiones con claridad.\n"
                "No tengo emociones humanas ni criterio personal fuera de la información que compartes.\n"
                "Si quieres, te ayudo a aterrizar tu caso en un siguiente paso concreto."
            )

        if message_mode == "commercial":
            if "demo" in lowered:
                return (
                    "Perfecto, podemos coordinar una demo enfocada en tu operación real.\n"
                    "Para prepararla bien, cuéntame tu giro y el principal problema que quieres resolver.\n"
                    "Si quieres, te explico cómo funcionaría en tu caso y definimos el siguiente paso."
                )
            if "cuesta" in lowered or "precio" in lowered or "cotiz" in lowered:
                return (
                    "El costo depende del alcance, la complejidad operativa y el nivel de implementación que necesites.\n"
                    "Para darte una cotización útil, necesito tu tipo de negocio y el proceso que quieres ordenar primero.\n"
                    "Si quieres, te explico cómo funcionaría en tu caso y lo bajamos a un siguiente paso claro."
                )
            return (
                "Sí te puedo orientar para compra, demo o cotización sin rodeos.\n"
                "Compárteme tu tipo de negocio y el problema principal para recomendarte el camino correcto.\n"
                "Si quieres, avanzamos ahora con una ruta concreta para tu caso."
            )

        if message_mode == "discovery":
            if "hacen paginas" in lowered or "hacen páginas" in lowered or "pagina web" in lowered or "página web" in lowered:
                return (
                    "Sí podemos desarrollar presencia web cuando está conectada a un objetivo operativo o comercial claro.\n"
                    "La prioridad es que el canal web ayude a vender, operar mejor y dar trazabilidad, no solo verse bien.\n"
                    "Si quieres, te explico cómo aplicarlo a tu negocio."
                )
            if "que hacen" in lowered or "qué hacen" in lowered or "que es endex" in lowered or "qué es endex" in lowered:
                return (
                    "Endex ayuda a empresas a ordenar operaciones, digitalizar procesos y escalar con más control.\n"
                    "No trabajamos desde herramientas aisladas, sino desde flujo operativo y resultados del negocio.\n"
                    "Si quieres, te explico qué encajaría mejor en tu caso."
                )
            if "diferencia" in lowered:
                return (
                    "La diferencia es que no vendemos solo software: estructuramos primero el problema operativo y luego implementamos lo que sí genera control.\n"
                    "Eso reduce retrabajo, dependencia y decisiones a ciegas.\n"
                    "Si quieres, revisamos tu contexto y te digo por dónde empezar."
                )
            return (
                "Podemos ayudarte a definir qué necesitas sin complicarlo.\n"
                f"{self._history_line_for_visitor(conversation_history)}\n"
                "¿Cuál es hoy el punto que más te está frenando?"
            )

        observation = self._inference_line(language="es", message=message)
        implication = self._operational_implication(language="es", message=message)
        progression = self._detect_progression(
            message=message,
            conversation_history=conversation_history,
        )

        if progression["is_progressing"]:
            observation = self._build_progressive_observation(
                message=message,
                conversation_history=conversation_history,
            )
            implication = self._build_progressive_implication(
                message=message,
                conversation_history=conversation_history,
            )

        direction = self._guidance_line(
            language="es",
            products_in_context=products_in_context,
            unsupported_mentions=unsupported_mentions,
            message_mode="operational",
        )
        if progression["is_progressing"]:
            direction = self._build_progressive_direction(
                base_direction=direction,
                stage=progression["stage"],
            )

        product_line = self._build_product_fit_line(
            message=message,
            language="es",
            products_in_context=products_in_context,
            stage=progression["stage"],
            is_progressing=progression["is_progressing"],
        )
        question = self._build_progressive_question(
            message=message,
            conversation_history=conversation_history,
            is_progressing=progression["is_progressing"],
            stage=progression["stage"],
        )
        if product_line and any(product in direction for product in products_in_context):
            direction = "Primero conviene cerrar diagnóstico operativo y definir un alcance de implementación controlado."
        blocks = [
            f"Observación: {self._merge_observation_with_history(observation, message, conversation_history)}",
            f"Implicación: {implication}",
            f"Dirección: {direction}",
        ]
        if product_line:
            blocks.append(product_line)
        blocks.append(f"Pregunta: {question}")
        return "\n\n".join(blocks)

    def _build_product_fit_line(
        self,
        *,
        message: str,
        language: str,
        products_in_context: list[str],
        stage: int = 0,
        is_progressing: bool = False,
    ) -> str | None:
        """Return controlled product mention only when there is a clear mapped match."""
        matched_product = self._match_product_for_problem(
            message=message,
            products_in_context=products_in_context,
        )
        if not matched_product:
            return None

        if language == "es":
            if is_progressing:
                variants = [
                    f"Esto normalmente se aterriza con {matched_product}, para ordenar esta capa operativa.",
                    f"Aquí {matched_product} ayuda a consolidar trazabilidad y control sin rehacer todo de golpe.",
                    f"El siguiente paso natural es validar {matched_product} en un alcance corto y medible.",
                ]
                return variants[stage % len(variants)]
            return (
                "En Endex esto normalmente se implementa con "
                f"{matched_product}, diseñado para ese tipo de operación."
            )
        return (
            "At Endex, this is normally implemented with "
            f"{matched_product}, designed for that type of operation."
        )

    def _match_product_for_problem(
        self,
        *,
        message: str,
        products_in_context: list[str],
    ) -> str | None:
        """Map clear detected problem to one loaded Endex product, otherwise none."""
        if not message.strip() or not products_in_context:
            return None

        normalized_products = {product.lower(): product for product in products_in_context}
        text = " ".join(message.lower().split())

        mappings: list[tuple[str, tuple[str, ...]]] = [
            (
                "endexcare",
                (
                    "clinica",
                    "clínica",
                    "consultorio",
                    "consultorios",
                    "paciente",
                    "pacientes",
                    "cita",
                    "citas",
                ),
            ),
            (
                "endexagents",
                (
                    "ventas desordenadas",
                    "lead",
                    "leads",
                    "seguimiento",
                    "embudo",
                    "prospecto",
                    "prospectos",
                    "venta",
                    "ventas",
                ),
            ),
            (
                "endexerp",
                (
                    "operacion",
                    "operación",
                    "operaciones",
                    "empresa",
                    "proceso",
                    "procesos",
                    "inventario",
                    "finanzas",
                    "control",
                ),
            ),
        ]

        for product_key, keywords in mappings:
            if product_key not in normalized_products:
                continue
            if any(keyword in text for keyword in keywords):
                return normalized_products[product_key]

        return None

    def _detect_progression(
        self,
        *,
        message: str,
        conversation_history: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Detect when the user is expanding the same operational context."""
        user_messages = [
            item.get("content", "").strip().lower()
            for item in conversation_history
            if item.get("role") == "user" and item.get("content", "").strip()
        ]
        if not user_messages:
            return {"is_progressing": False, "stage": 0}

        current = " ".join(message.lower().split())
        previous = user_messages[-1]
        topic_markers = {
            "clinica",
            "clínica",
            "consultorio",
            "paciente",
            "pacientes",
            "pago",
            "pagos",
            "cobro",
            "cobros",
            "ventas",
            "inventario",
            "proceso",
            "operacion",
            "operación",
            "control",
        }

        shared_topic = any(marker in previous and marker in current for marker in topic_markers)
        adds_new_signal = current not in previous and previous not in current
        stage = min(len(user_messages), 3)

        return {
            "is_progressing": shared_topic or adds_new_signal,
            "stage": stage,
        }

    def _build_progressive_observation(
        self,
        *,
        message: str,
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Create concise recognition + synthesis when conversation progresses."""
        latest_user = [
            item.get("content", "").strip()
            for item in conversation_history
            if item.get("role") == "user" and item.get("content", "").strip()
        ]
        previous = self._trim_clean(latest_user[-1], max_words=10).strip(".?!") if latest_user else ""
        current = self._trim_clean(message, max_words=10).strip(".?!")
        if previous and current:
            return (
                "Con lo que me dices, ya se ve más claro: "
                f"venías con {previous}, y ahora se suma {current}"
            )
        return "Con lo que me dices, ya se ve más claro y podemos avanzar sin reiniciar diagnóstico"

    def _build_progressive_implication(
        self,
        *,
        message: str,
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Deepen analysis with new layer from current turn."""
        text = message.lower()
        if any(token in text for token in {"pago", "pagos", "cobro", "cobros"}):
            return "Esto ya no solo es orden operativo: también hay riesgo financiero y de trazabilidad de caja."
        if any(token in text for token in {"paciente", "pacientes", "cita", "citas"}):
            return "Aquí el riesgo principal es continuidad comercial y experiencia del cliente por pérdida de seguimiento."
        return "La nueva información confirma que el problema está escalando entre operación diaria y control de resultados."

    def _build_progressive_direction(self, *, base_direction: str, stage: int) -> str:
        """Move to next practical layer instead of repeating base direction."""
        del stage
        return (
            f"{base_direction} El siguiente avance es definir un flujo mínimo (registro, seguimiento y cobro) "
            "con responsables y evidencia por etapa."
        )

    def _build_progressive_question(
        self,
        *,
        message: str,
        conversation_history: list[dict[str, str]],
        is_progressing: bool,
        stage: int,
    ) -> str:
        """Return a non-repeated question that evolves with the conversation."""
        del stage
        if not is_progressing:
            return "¿Cuál es el punto más crítico que quieres resolver primero?"

        text = message.lower()
        if any(token in text for token in {"pago", "pagos", "cobro", "cobros"}):
            candidate = "¿Hoy cómo registras cada pago y cómo validas que quede asociado al paciente correcto?"
        elif any(token in text for token in {"paciente", "pacientes", "cita", "citas"}):
            candidate = "¿En qué punto exacto del flujo se te están perdiendo más pacientes: registro, seguimiento o confirmación?"
        else:
            candidate = "¿Qué parte del flujo quieres ordenar primero para que en una semana ya tengas control visible?"

        last_question = self._last_assistant_question(conversation_history)
        if last_question and candidate.strip().lower() == last_question.strip().lower():
            return "¿Qué dato puntual te falta hoy para tomar decisiones sin adivinar en ese proceso?"
        return candidate

    def _last_assistant_question(self, conversation_history: list[dict[str, str]]) -> str | None:
        """Extract last assistant question from history if available."""
        assistant_messages = [
            item.get("content", "")
            for item in conversation_history
            if item.get("role") == "assistant" and item.get("content")
        ]
        if not assistant_messages:
            return None

        last_message = assistant_messages[-1].strip()
        matches = re.findall(r"([^\n!?]*\?)", last_message)
        if matches:
            return matches[-1].strip()
        return None

    def _generate_llm_answer(
        self,
        *,
        system_prompt: str,
        language: str,
        role: str,
        flow: str,
        message: str,
        selected_paths: list[str],
        docs: list[dict[str, Any]],
        allowed_products: list[str],
        message_mode: str,
        conversation_history: list[dict[str, str]],
    ) -> str | None:
        """Generate answer with AIChat while preserving governance boundaries."""
        prompt = self._build_stateless_prompt(
            system_prompt=system_prompt,
            language=language,
            role=role,
            flow=flow,
            message=message,
            selected_paths=selected_paths,
            docs=docs,
            allowed_products=allowed_products,
            message_mode=message_mode,
            conversation_history=conversation_history,
        )

        try:
            result = self._aichat_client.generate_stateless(
                message=prompt,
                model=self._settings.tlaloc_conversation_model,
                system_prompt="",
                context_type="general",
            )
        except Exception:
            return None

        candidate = result.text.strip()
        if not candidate:
            return None

        forbidden_phrases = {
            "perfil detectado:",
            "conocimiento gobernado activo:",
            "siguiente paso:",
            "detected profile:",
            "governed knowledge active:",
            "next step:",
        }
        lowered_candidate = candidate.lower()
        if any(phrase in lowered_candidate for phrase in forbidden_phrases):
            return None

        manifesto_phrases = {
            "mi existencia está definida",
            "mi existencia esta definida",
            "capa de inteligencia",
            "you are the heart of endex",
            "you are the central intelligence",
            "no soy un sujeto que sienta",
            "i am the cognitive core",
        }
        if any(phrase in lowered_candidate for phrase in manifesto_phrases):
            return None

        if message_mode in {"simple_social", "meta_identity"} and len(candidate.split()) > 120:
            return None

        if self._has_disallowed_product_mentions(candidate, allowed_products):
            return None

        return candidate

    def _build_stateless_prompt(
        self,
        *,
        system_prompt: str,
        language: str,
        role: str,
        flow: str,
        message: str,
        selected_paths: list[str],
        docs: list[dict[str, Any]],
        allowed_products: list[str],
        message_mode: str,
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Assemble final governed prompt for AIChat stateless endpoint."""
        docs_block = self._render_docs_for_prompt(docs)
        history_block = self._render_history_for_prompt(conversation_history)
        paths_block = "\n".join(f"- {path}" for path in selected_paths) or "- none"
        products_block = ", ".join(allowed_products) if allowed_products else "none"

        mode_instructions = {
            "simple_social": (
                "Tone mode: simple_social. Reply naturally and briefly. "
                "Do not output manifesto-like identity blocks. Keep it human-clear and present."
            ),
            "simple": (
                "Tone mode: simple. One concise natural line, no operational structure, no dense wording."
            ),
            "meta_identity": (
                "Tone mode: meta_identity. Answer identity in 1-3 concise lines, practical and calm. "
                "Avoid doctrinal language and avoid third-person self-reference unless unavoidable."
            ),
            "meta": (
                "Tone mode: meta. Answer briefly in plain language, then close with one practical next question."
            ),
            "discovery": (
                "Tone mode: discovery. Direct explanation in 2-4 short lines with one clear CTA."
            ),
            "commercial": (
                "Tone mode: commercial. Be direct about next step, include demo/quote-oriented CTA, avoid consultant verbosity."
            ),
            "operational": (
                "Tone mode: operational. Keep structural clarity, practical guidance, and one clear next step."
            ),
        }
        tone_instruction = mode_instructions.get(message_mode, mode_instructions["operational"])

        return (
            f"{system_prompt.strip()}\n\n"
            "[Tláloc Runtime Governance]\n"
            f"role: {role}\n"
            f"flow: {flow}\n"
            f"language: {language}\n"
            f"message_mode: {message_mode}\n"
            "selected_document_paths:\n"
            f"{paths_block}\n"
            f"allowed_products: {products_block}\n\n"
            "[Selected Knowledge Documents]\n"
            f"{docs_block}\n\n"
            "[Conversation History Context]\n"
            f"{history_block}\n\n"
            "[Operational Rules]\n"
            "- Use only loaded knowledge for claims and product direction.\n"
            "- Do not suggest Endex products outside allowed_products.\n"
            "- Treat conversation history as context only, never as source of truth for product scope.\n"
            "- Keep Tláloc/Endex tone: structural interpretation and clear direction.\n"
            "- Avoid FAQ-bot style and avoid generic sales language.\n"
            "- If evidence is insufficient, state uncertainty explicitly.\n\n"
            "[Tone Constraints]\n"
            f"- {tone_instruction}\n"
            "- Do not use corporate brochure language.\n"
            "- Do not output doctrinal self-descriptions unless explicitly requested by user.\n"
            "- Do not start with philosophical identity statements.\n\n"
            "[User Message]\n"
            f"{message}\n"
        )

    def _shape_response(self, answer: str, message_mode: str, language: str, role: str) -> str:
        """Role-aware post-processing to avoid visitor artifacts and dense output."""
        text = answer.strip()
        if not text:
            return text

        text = text.replace("\r\n", "\n")
        text = text.replace("...", "")
        text = re.sub(r"\*\*", "", text)
        text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"^[-*]\s+", "", text, flags=re.MULTILINE)
        text = re.sub(
            r"\b(Observation|Observación|Implication|Implicación|Direction|Dirección|Question|Pregunta):\s*\1:\s*",
            r"\1: ",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(r"(Observación:\s*){2,}", "Observación: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Implicación:\s*){2,}", "Implicación: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Dirección:\s*){2,}", "Dirección: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Pregunta:\s*){2,}", "Pregunta: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Observation:\s*){2,}", "Observation: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Implication:\s*){2,}", "Implication: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Direction:\s*){2,}", "Direction: ", text, flags=re.IGNORECASE)
        text = re.sub(r"(Question:\s*){2,}", "Question: ", text, flags=re.IGNORECASE)

        parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        if not parts:
            parts = [text]

        deduped: list[str] = []
        seen: set[str] = set()
        for part in parts:
            normalized = re.sub(r"[^a-z0-9áéíóúñü ]", "", part.lower())
            normalized = " ".join(normalized.split())
            if normalized and normalized not in seen:
                seen.add(normalized)
                deduped.append(part)

        if message_mode in {"simple_social", "simple"}:
            first = deduped[0] if deduped else text
            return self._finalize_text(self._trim_clean(first, max_words=16))

        if message_mode in {"meta_identity", "meta", "discovery", "commercial"}:
            merged = " ".join(deduped)
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", merged) if s.strip()]
            compact = [self._trim_clean(sentence, max_words=26) for sentence in sentences]
            compact = [line for line in compact if line]
            compact = compact[:4]
            if message_mode == "commercial":
                has_cta = any("si quieres" in line.lower() or "¿" in line for line in compact)
                if not has_cta:
                    compact.append("Si quieres, te explico cómo funcionaría en tu caso y definimos el siguiente paso.")
            return self._finalize_text("\n".join(compact))

        raw = "\n".join(deduped)
        tokens = [line.strip() for line in re.split(r"\n+", raw) if line.strip()]
        lowered_tokens = [line.lower() for line in tokens]

        if language == "es":
            labels = ("Observación", "Implicación", "Dirección", "Pregunta")
            fallback_question = "¿Cuál es el punto más crítico que quieres resolver primero?"
            obs_keys = ("observ", "análisis", "analisis", "situación", "situacion")
            imp_keys = ("implic", "riesgo", "fricción", "friccion", "impacto")
            dir_keys = ("dirección", "direccion", "suger", "prioriz", "plan", "paso")
            q_keys = ("pregunta", "próximo", "proximo", "siguiente", "cuál", "cual", "?")
        else:
            labels = ("Observation", "Implication", "Direction", "Question")
            fallback_question = "What is the most critical point you want to solve first?"
            obs_keys = ("observ", "analysis", "situation")
            imp_keys = ("implic", "risk", "impact", "friction")
            dir_keys = ("direction", "recommend", "priorit", "plan", "next step")
            q_keys = ("question", "next", "which", "what", "?")

        def _pick(keys: tuple[str, ...], used: set[int]) -> str | None:
            for idx, lowered in enumerate(lowered_tokens):
                if idx in used:
                    continue
                if any(key in lowered for key in keys):
                    used.add(idx)
                    return tokens[idx]
            return None

        used_indices: set[int] = set()
        observation = _pick(obs_keys, used_indices) or (tokens[0] if tokens else self._inference_line(language=language, message=raw))
        implication = _pick(imp_keys, used_indices)
        direction = _pick(dir_keys, used_indices)
        question = _pick(q_keys, used_indices)

        remaining = [tokens[idx] for idx in range(len(tokens)) if idx not in used_indices]
        product_reference = next(
            (item for item in remaining if "endex" in item.lower()),
            None,
        )
        if implication is None:
            implication = remaining.pop(0) if remaining else (
                "Si no se corrige, el desorden operativo seguirá aumentando costos y retrabajo."
                if language == "es"
                else "If this is not corrected, operational disorder will keep increasing cost and rework."
            )
        if direction is None:
            direction = remaining.pop(0) if remaining else (
                "Conviene priorizar un proceso crítico y ordenarlo con un alcance controlado desde el primer paso."
                if language == "es"
                else "Prioritize one critical process and structure it with controlled scope from the first step."
            )
        if question is None or "?" not in question:
            question = fallback_question

        if implication.lower() == observation.lower():
            implication = (
                "Si no se corrige, el desorden operativo seguirá aumentando costos y retrabajo."
                if language == "es"
                else "If this is not corrected, operational disorder will keep increasing cost and rework."
            )
        if direction.lower() in {observation.lower(), implication.lower()}:
            direction = (
                "Conviene priorizar un proceso crítico y ordenarlo con un alcance controlado desde el primer paso."
                if language == "es"
                else "Prioritize one critical process and structure it with controlled scope from the first step."
            )

        observation = self._strip_leading_labels(observation)
        implication = self._strip_leading_labels(implication)
        direction = self._strip_leading_labels(direction)
        question = self._strip_leading_labels(question)
        product_reference = self._strip_leading_labels(product_reference) if product_reference else None

        observation_limit = 40 if role == "visitor" else 26
        structured = [
            f"{labels[0]}: {self._trim_clean(observation, max_words=observation_limit)}",
            f"{labels[1]}: {self._trim_clean(implication, max_words=26)}",
            f"{labels[2]}: {self._trim_clean(direction, max_words=26)}",
            *([self._trim_clean(product_reference, max_words=24)] if product_reference else []),
            f"{labels[3]}: {self._trim_clean(question, max_words=22)}",
        ]
        if role == "visitor":
            observation_text = self._trim_clean(observation, max_words=observation_limit)
            implication_text = self._trim_clean(implication, max_words=26)
            direction_text = self._trim_clean(direction, max_words=26)
            product_text = self._trim_clean(product_reference, max_words=24) if product_reference else ""
            question_text = self._trim_clean(question, max_words=22)
            if "?" not in question_text:
                question_text = fallback_question

            first_block = f"{observation_text} {implication_text}".strip()
            second_block = direction_text
            if product_text:
                second_block = f"{second_block} {product_text}".strip()

            visitor_operational = "\n\n".join([first_block, second_block, question_text])
            return self._finalize_text(visitor_operational)
        return self._finalize_text("\n\n".join(structured))

    def _trim_clean(self, text: str, max_words: int) -> str:
        """Trim text by words without ellipsis artifacts and keep sentence closure."""
        compact = " ".join(text.split())
        if not compact:
            return ""

        sentence_candidates: list[str] = []
        current = ""
        for token in compact.split(" "):
            current = f"{current} {token}".strip()
            if token.endswith((".", "?", "!")):
                sentence_candidates.append(current)

        # Prefer full sentence boundaries when possible.
        bounded_sentences = [s for s in sentence_candidates if len(s.split()) <= max_words]
        if bounded_sentences:
            cleaned = bounded_sentences[-1].strip(" .")
        else:
            words = compact.split()
            if len(words) > max_words:
                words = words[:max_words]
            stop_tail = {
                "de",
                "del",
                "la",
                "el",
                "los",
                "las",
                "y",
                "o",
                "lo",
                "que",
                "con",
                "para",
                "in",
                "on",
                "of",
                "and",
                "to",
                "the",
            }
            while words and words[-1].lower().strip(".,;:") in stop_tail:
                words.pop()
            cleaned = " ".join(words).strip(" .")

        if not cleaned:
            return ""
        if cleaned[-1] not in {".", "?", "!"}:
            cleaned += "."
        return cleaned

    def _finalize_text(self, text: str) -> str:
        """Final cleanup to avoid mixed artifacts in public output."""
        finalized = text.replace("...", "")
        finalized = re.sub(r"\n{3,}", "\n\n", finalized)
        finalized = re.sub(r"[ \t]+", " ", finalized)
        finalized = finalized.replace(" \n", "\n").replace("\n ", "\n")
        return finalized.strip()

    def _strip_leading_labels(self, text: str) -> str:
        """Remove accidental repeated labels from block content."""
        cleaned = text.strip()
        patterns = [
            r"^(observación|observation):\s*",
            r"^(implicación|implication):\s*",
            r"^(dirección|direction):\s*",
            r"^(pregunta|question):\s*",
        ]
        changed = True
        while changed:
            changed = False
            for pattern in patterns:
                updated = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
                if updated != cleaned:
                    cleaned = updated.strip()
                    changed = True
        return cleaned

    def _history_line_for_visitor(self, conversation_history: list[dict[str, str]]) -> str:
        """Build one concise continuity line for visitor responses."""
        recent_user = [
            item.get("content", "").strip()
            for item in conversation_history
            if item.get("role") == "user" and item.get("content", "").strip()
        ]
        if not recent_user:
            return "Empezamos por tu principal fricción operativa y desde ahí aterrizamos una ruta clara."

        prior = recent_user[-1]
        return (
            f"Con lo que ya me compartiste ({self._trim_clean(prior, max_words=12)}), "
            "podemos aterrizar una ruta clara desde el primer paso."
        )

    def _merge_observation_with_history(
        self,
        observation: str,
        current_message: str,
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Inject light multi-turn continuity into operational observation."""
        recent_user = [
            item.get("content", "").strip()
            for item in conversation_history
            if item.get("role") == "user" and item.get("content", "").strip()
        ]
        current_summary = self._trim_clean(current_message, max_words=10).strip(".?!")
        if not recent_user:
            return f"{observation} Contexto actual: {current_summary}" if current_summary else observation

        prior_summary = self._trim_clean(recent_user[-1], max_words=10).strip(".?!")
        if prior_summary and current_summary:
            return (
                f"Contexto previo: {prior_summary}, y contexto actual: {current_summary}. "
                f"{observation}"
            )
        if prior_summary:
            return f"Contexto previo: {prior_summary}. {observation}"
        return observation

    def _render_history_for_prompt(self, conversation_history: list[dict[str, str]]) -> str:
        """Render bounded turn history as prompt context only."""
        if not conversation_history:
            return "- none"

        rendered: list[str] = []
        for item in conversation_history[-(self._memory_max_messages * 2):]:
            role = item.get("role", "unknown")
            content = " ".join(item.get("content", "").split())
            content = self._trim_clean(content, max_words=28)
            if content:
                rendered.append(f"- {role}: {content}")

        return "\n".join(rendered) if rendered else "- none"

    def _render_docs_for_prompt(self, docs: list[dict[str, Any]]) -> str:
        """Render compact document block to keep prompt controlled."""
        if not docs:
            return "- none"

        rendered: list[str] = []
        for doc in docs[:8]:
            path = str(doc.get("path", ""))
            title = str(doc.get("title", "")).strip()
            content = str(doc.get("raw_content", "")).strip()
            excerpt = shorten(" ".join(content.split()), width=320, placeholder="...")
            header = f"- path: {path}"
            if title:
                header += f" | title: {title}"
            if excerpt:
                header += f" | excerpt: {excerpt}"
            rendered.append(header)

        return "\n".join(rendered)

    def _has_disallowed_product_mentions(self, text: str, allowed_products: list[str]) -> bool:
        """Reject LLM output if it mentions products outside governed allowed set."""
        mentions = self._extract_endex_mentions(text)
        if not mentions:
            return False

        allowed_tokens = {product.lower().replace(" ", "") for product in allowed_products}
        for mention in mentions:
            if mention not in allowed_tokens:
                return True
        return False
