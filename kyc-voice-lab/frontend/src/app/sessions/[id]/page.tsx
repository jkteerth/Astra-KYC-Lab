"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  Mic,
  Square,
  Play,
  RotateCcw,
  Volume2,
  VolumeX,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  ArrowRight,
  ShieldAlert,
  Loader2,
  Check,
  Ban,
  User,
  Sparkles,
  PhoneCall,
  PhoneOff,
  Radio,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Sliders,
  Send,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import {
  AnswerAttempt,
  Customer,
  Question,
  SessionWithCustomer,
  VerificationOutcome,
} from "@/types";
import { formatSeconds } from "@/lib/utils";

type CallMode = "live" | "manual";
type LiveState =
  | "idle"
  | "agent_speaking"
  | "listening"
  | "evaluating"
  | "agent_feedback"
  | "completed";

interface DialogueMessage {
  id: string;
  sender: "agent" | "caller" | "system";
  text: string;
  timestamp: string;
  outcome?: VerificationOutcome | null;
  outcomeReason?: string | null;
  attemptNumber?: number;
  latencySeconds?: number | null;
}

export default function CallSimulatorPage() {
  const params = useParams();
  const router = useRouter();
  const sessionId = params.id as string;

  const [sessionData, setSessionData] = useState<SessionWithCustomer | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [currentQIndex, setCurrentQIndex] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Call configuration & state
  const [callMode, setCallMode] = useState<CallMode>("live");
  const [liveState, setLiveState] = useState<LiveState>("idle");
  const [callDurationSeconds, setCallDurationSeconds] = useState<number>(0);
  const [isMuted, setIsMuted] = useState(false);
  const [showCheatSheet, setShowCheatSheet] = useState(true);

  // Answer attempt tracking
  const [latestAnswer, setLatestAnswer] = useState<AnswerAttempt | null>(null);
  const [questionAttempts, setQuestionAttempts] = useState<Record<number, number>>({});
  const [dialogueLog, setDialogueLog] = useState<DialogueMessage[]>([]);

  // Audio & Hardware states
  const [micPermission, setMicPermission] = useState<"granted" | "denied" | "prompt">("prompt");
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [audioLevel, setAudioLevel] = useState<number>(0);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStep, setProcessingStep] = useState<string>("");

  // Audio References
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const vadAnimationRef = useRef<number | null>(null);
  const callTimerRef = useRef<NodeJS.Timeout | null>(null);
  const recordingTimerRef = useRef<NodeJS.Timeout | null>(null);

  // VAD & Voice Flow Refs
  const speechDetectedRef = useRef(false);
  const silenceStartRef = useRef<number | null>(null);
  const liveStateRef = useRef<LiveState>("idle");
  liveStateRef.current = liveState;

  const currentQIndexRef = useRef<number>(0);
  currentQIndexRef.current = currentQIndex;

  const questionsRef = useRef<Question[]>([]);
  questionsRef.current = questions;

  const sessionDataRef = useRef<SessionWithCustomer | null>(null);
  sessionDataRef.current = sessionData;

  const dialogueEndRef = useRef<HTMLDivElement | null>(null);

  // Check microphone permissions on mount
  useEffect(() => {
    if (navigator.permissions && navigator.permissions.query) {
      navigator.permissions
        .query({ name: "microphone" as PermissionName })
        .then((permissionStatus) => {
          setMicPermission(permissionStatus.state as any);
          permissionStatus.onchange = () => {
            setMicPermission(permissionStatus.state as any);
          };
        })
        .catch(() => {});
    }
  }, []);

  // Fetch session and question data
  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      const [sData, qData] = await Promise.all([
        api.getSession(sessionId),
        api.getSessionQuestions(sessionId),
      ]);
      setSessionData(sData);
      setQuestions(qData);
      const startingIndex = sData.current_question_index || 0;
      setCurrentQIndex(startingIndex);
    } catch (e: any) {
      setError(e.message || "Failed to load session details.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (sessionId) {
      fetchData();
    }
  }, [sessionId]);

  // Clean up all audio, speech, timers on unmount
  useEffect(() => {
    return () => {
      stopAllMedia();
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // Auto scroll dialogue
  useEffect(() => {
    dialogueEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [dialogueLog]);

  const stopAllMedia = () => {
    if (callTimerRef.current) clearInterval(callTimerRef.current);
    if (recordingTimerRef.current) clearInterval(recordingTimerRef.current);
    if (vadAnimationRef.current) cancelAnimationFrame(vadAnimationRef.current);

    if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
      mediaRecorderRef.current.stop();
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    if (audioContextRef.current && audioContextRef.current.state !== "closed") {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
  };

  const currentQuestion = questions[currentQIndex];
  const isLastQuestion = currentQIndex === questions.length - 1;
  const currentAttempts = questionAttempts[currentQIndex] || 0;

  // Append a message to the live dialogue
  const addDialogueMessage = useCallback(
    (
      sender: "agent" | "caller" | "system",
      text: string,
      extra?: {
        outcome?: VerificationOutcome | null;
        outcomeReason?: string | null;
        attemptNumber?: number;
        latencySeconds?: number | null;
      }
    ) => {
      const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      setDialogueLog((prev) => [
        ...prev,
        {
          id: Math.random().toString(36).substring(2, 9),
          sender,
          text,
          timestamp: now,
          ...extra,
        },
      ]);
    },
    []
  );

  // Web Speech Synthesis helper
  const speakText = useCallback(
    (text: string, onEndCallback?: () => void) => {
      if (!("speechSynthesis" in window)) {
        if (onEndCallback) onEndCallback();
        return;
      }

      window.speechSynthesis.cancel();

      if (isMuted) {
        // If muted, simulate delay and complete
        setTimeout(() => {
          if (onEndCallback) onEndCallback();
        }, 1200);
        return;
      }

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "en-IN";
      utterance.rate = 0.98;
      utterance.pitch = 1.0;

      utterance.onend = () => {
        if (onEndCallback) onEndCallback();
      };

      utterance.onerror = (e) => {
        console.warn("Speech synthesis notice:", e);
        if (onEndCallback) onEndCallback();
      };

      window.speechSynthesis.speak(utterance);
    },
    [isMuted]
  );

  // Initialize Microphone & Web Audio Analyser
  const ensureMediaStream = async () => {
    if (mediaStreamRef.current && mediaStreamRef.current.active) {
      return mediaStreamRef.current;
    }

    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
        channelCount: 1,
      },
    });

    mediaStreamRef.current = stream;
    setMicPermission("granted");

    // AudioContext for real-time waveform & VAD
    const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
    if (AudioCtx) {
      const ctx = new AudioCtx();
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);

      audioContextRef.current = ctx;
      analyserRef.current = analyser;
    }

    return stream;
  };

  // ----------------------------------------------------
  // CONTINUOUS LIVE CALL WORKFLOW ENGINE
  // ----------------------------------------------------

  // Start the entire Live Call simulation
  const startLiveCall = async () => {
    try {
      setError(null);
      await ensureMediaStream();

      // Start call timer
      setCallDurationSeconds(0);
      if (callTimerRef.current) clearInterval(callTimerRef.current);
      callTimerRef.current = setInterval(() => {
        setCallDurationSeconds((prev) => prev + 1);
      }, 1000);

      addDialogueMessage(
        "system",
        `[Call Connected] Live automated KYC session initialized with ${sessionData?.customer.full_name}. Hands-free continuous evaluation active.`
      );

      // Trigger first question
      executeQuestionTurn(0, false);
    } catch (e: any) {
      if (e.name === "NotAllowedError" || e.name === "PermissionDeniedError") {
        setMicPermission("denied");
        setError("Microphone permission was denied. Please allow microphone access in your browser.");
      } else {
        setError(`Failed to connect live call: ${e.message}`);
      }
    }
  };

  // Execute a Question Turn
  const executeQuestionTurn = (qIndex: number, isRetry = false, retryPrefix = "") => {
    const qList = questionsRef.current;
    if (qIndex >= qList.length) {
      handleFinalCallCompletion();
      return;
    }

    const targetQuestion = qList[qIndex];
    setCurrentQIndex(qIndex);
    setLiveState("agent_speaking");

    const promptToSpeak = isRetry
      ? `${retryPrefix} ${targetQuestion.prompt_text}`
      : targetQuestion.prompt_text;

    addDialogueMessage("agent", promptToSpeak);

    speakText(promptToSpeak, () => {
      // Once agent finishes speaking, immediately transition to listening
      startContinuousListening();
    });
  };

  // Start continuous listening with Voice Activity Detection (VAD)
  const startContinuousListening = async () => {
    try {
      const stream = await ensureMediaStream();
      setLiveState("listening");
      setIsRecording(true);
      setRecordingSeconds(0);
      audioChunksRef.current = [];
      speechDetectedRef.current = false;
      silenceStartRef.current = null;

      // Reset recording timer
      if (recordingTimerRef.current) clearInterval(recordingTimerRef.current);
      recordingTimerRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);

      // Setup MediaRecorder
      const mimeTypes = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/mp4",
      ];
      let selectedMime = "";
      for (const m of mimeTypes) {
        if (MediaRecorder.isTypeSupported(m)) {
          selectedMime = m;
          break;
        }
      }

      const recorder = selectedMime
        ? new MediaRecorder(stream, { mimeType: selectedMime })
        : new MediaRecorder(stream);

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        setIsRecording(false);
        if (recordingTimerRef.current) clearInterval(recordingTimerRef.current);
        if (vadAnimationRef.current) cancelAnimationFrame(vadAnimationRef.current);

        const audioBlob = new Blob(audioChunksRef.current, {
          type: selectedMime || "audio/webm",
        });

        if (audioBlob.size === 0) {
          addDialogueMessage("system", "No audio captured. Please speak into your microphone.");
          handleAnswerEvaluationResult(null);
          return;
        }

        // Process answer
        await evaluateAnswerSubmission(audioBlob);
      };

      mediaRecorderRef.current = recorder;
      recorder.start(250); // Slices every 250ms

      // Start VAD Loop
      startVadLoop();
    } catch (e: any) {
      setError(`Audio recording error: ${e.message}`);
    }
  };

  // Voice Activity Detection loop using AnalyserNode
  const startVadLoop = () => {
    const analyser = analyserRef.current;
    if (!analyser) return;

    const bufferLength = analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);

    const checkAudioEnergy = () => {
      if (liveStateRef.current !== "listening") return;

      analyser.getByteFrequencyData(dataArray);

      // Calculate average volume
      let sum = 0;
      for (let i = 0; i < bufferLength; i++) {
        sum += dataArray[i];
      }
      const avg = sum / bufferLength;
      setAudioLevel(avg);

      const SPEECH_ENERGY_THRESHOLD = 14; // Threshold above background noise
      const SILENCE_DURATION_MS = 1300;   // 1.3 seconds of silence to finalize answer

      if (avg > SPEECH_ENERGY_THRESHOLD) {
        // Voice is actively detected
        speechDetectedRef.current = true;
        silenceStartRef.current = null;
      } else if (speechDetectedRef.current) {
        // Speech was detected previously, now quiet
        if (!silenceStartRef.current) {
          silenceStartRef.current = performance.now();
        } else {
          const silentTime = performance.now() - silenceStartRef.current;
          if (silentTime >= SILENCE_DURATION_MS) {
            // User finished speaking! Stop recording automatically
            if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
              mediaRecorderRef.current.stop();
              return; // Stop animation loop
            }
          }
        }
      }

      vadAnimationRef.current = requestAnimationFrame(checkAudioEnergy);
    };

    vadAnimationRef.current = requestAnimationFrame(checkAudioEnergy);
  };

  // Manual trigger if user wants to finalize speaking without waiting for silence
  const finishSpeakingNow = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
      mediaRecorderRef.current.stop();
    }
  };

  // Upload and evaluate answer in the background
  const evaluateAnswerSubmission = async (audioBlob: Blob) => {
    const qIndex = currentQIndexRef.current;
    const qList = questionsRef.current;
    const targetQ = qList[qIndex];
    if (!targetQ) return;

    try {
      setLiveState("evaluating");
      setIsProcessing(true);
      setProcessingStep("Simultaneously evaluating answer in background...");

      // 1. Submit audio recording
      const answerAttempt = await api.submitAnswer(
        sessionId,
        targetQ.index,
        targetQ.field,
        targetQ.type,
        audioBlob
      );

      // 2. Transcribe & Verify locally
      setProcessingStep("Local speech-to-text & deterministic KYC matching...");
      const transcribed = await api.transcribeAnswer(sessionId, answerAttempt.id);

      setLatestAnswer(transcribed);
      setQuestionAttempts((prev) => ({
        ...prev,
        [qIndex]: (prev[qIndex] || 0) + 1,
      }));

      // Append to dialogue log
      addDialogueMessage("caller", transcribed.transcript || "(Inaudible / Silence)", {
        outcome: transcribed.outcome,
        outcomeReason: transcribed.outcome_reason,
        attemptNumber: transcribed.attempt_number,
        latencySeconds: transcribed.total_processing_seconds,
      });

      setIsProcessing(false);
      setProcessingStep("");

      // Route continuous flow based on outcome
      handleAnswerEvaluationResult(transcribed);
    } catch (e: any) {
      setIsProcessing(false);
      setError(`Evaluation error: ${e.message}`);
      handleAnswerEvaluationResult(null);
    }
  };

  // Handle outcome & adaptive agent speech
  const handleAnswerEvaluationResult = (answer: AnswerAttempt | null) => {
    const qIndex = currentQIndexRef.current;
    const qList = questionsRef.current;
    const targetQ = qList[qIndex];
    const attemptNum = (questionAttempts[qIndex] || 0) + 1;

    setLiveState("agent_feedback");

    if (answer && answer.outcome === "MATCH") {
      // Positive Match Flow
      const matchSpeech = "Thank you, that matches our KYC records.";
      addDialogueMessage("agent", matchSpeech);

      speakText(matchSpeech, () => {
        // Natural brief conversational gap before next question
        setTimeout(() => {
          if (qIndex < qList.length - 1) {
            executeQuestionTurn(qIndex + 1, false);
          } else {
            handleFinalCallCompletion();
          }
        }, 600);
      });
    } else {
      // Mismatch or Inaudible Flow
      const maxRetries = 3;
      if (attemptNum >= maxRetries) {
        // Max retries reached
        const maxNotice =
          "We were unable to verify this detail after multiple attempts. This item has been flagged for manual compliance review. Moving to the next question.";
        addDialogueMessage("agent", maxNotice);

        speakText(maxNotice, () => {
          setTimeout(() => {
            if (qIndex < qList.length - 1) {
              executeQuestionTurn(qIndex + 1, false);
            } else {
              handleFinalCallCompletion();
            }
          }, 800);
        });
      } else {
        // Immediate Clarification & Re-asking as per implement.md:
        // "in case that words are not matching or things are not working as per the requirement, then immediately after or within milliseconds or seconds, right, it should again cover the same question mentioning that the previous answer did not match for KYC details. Can you confirm again? And then ask the question again"
        const retryPrefix =
          "The previous answer did not match our KYC details. Can you confirm again?";

        executeQuestionTurn(qIndex, true, retryPrefix);
      }
    }
  };

  // Complete session automatically when call finishes
  const handleFinalCallCompletion = async () => {
    setLiveState("completed");
    stopAllMedia();

    const completionSpeech =
      "All verification questions have been completed. Generating your KYC audit report now.";
    addDialogueMessage("agent", completionSpeech);

    speakText(completionSpeech, async () => {
      try {
        setIsProcessing(true);
        setProcessingStep("Finalizing KYC verification report...");
        await api.completeSession(sessionId);
        router.push(`/results/${sessionId}`);
      } catch (e: any) {
        setError(`Failed to finalize session: ${e.message}`);
        setIsProcessing(false);
      }
    });
  };

  // Pause / Stop Live Call
  const pauseLiveCall = () => {
    stopAllMedia();
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setLiveState("idle");
    setIsRecording(false);
    addDialogueMessage("system", "[Call Paused] Live simulation paused by operator.");
  };

  // Repeat current question prompt
  const repeatCurrentPrompt = () => {
    if (!currentQuestion) return;
    executeQuestionTurn(currentQIndex, false);
  };

  // Skip question
  const skipToNextQuestion = () => {
    if (currentQIndex < questions.length - 1) {
      stopAllMedia();
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
      addDialogueMessage("system", `[Skipped] Question #${currentQIndex + 1} skipped.`);
      executeQuestionTurn(currentQIndex + 1, false);
    }
  };

  // Cancel session
  const handleCancelSession = async () => {
    if (!confirm("Are you sure you want to cancel this verification session? It will be marked INCOMPLETE."))
      return;
    try {
      stopAllMedia();
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
      await api.cancelSession(sessionId);
      router.push(`/results/${sessionId}`);
    } catch (e: any) {
      alert(`Cancellation failed: ${e.message}`);
    }
  };

  // Ground Truth Helper Data for Cheat Sheet
  const getGroundTruthAnswers = () => {
    const c = sessionData?.customer;
    if (!c) return [];
    return [
      {
        field: "identity_confirmation",
        label: "Full Name Confirmation",
        expected: c.full_name,
        spokenPhrase: "Yes / Yes speaking / That's me",
        mismatchTest: "No / Wrong person",
      },
      {
        field: "date_of_birth",
        label: "Date of Birth",
        expected: c.date_of_birth,
        spokenPhrase: `My date of birth is ${c.date_of_birth}`,
        mismatchTest: "1st January 2000",
      },
      {
        field: "city",
        label: "Registered City",
        expected: c.city,
        spokenPhrase: `${c.city} / I live in ${c.city}`,
        mismatchTest: "Pune / Kolkata",
      },
      {
        field: "postal_code",
        label: "Postal Code (PIN Code)",
        expected: c.postal_code,
        spokenPhrase: `${c.postal_code} / My postal code is ${c.postal_code}`,
        mismatchTest: "123456 / 999999",
      },
      {
        field: "email",
        label: "Email Address",
        expected: c.email,
        spokenPhrase: c.email.replace("@", " at ").replace(".", " dot "),
        mismatchTest: "wrong.email at gmail dot com",
      },
      {
        field: "account_reference",
        label: "Account Reference",
        expected: c.account_reference,
        spokenPhrase: c.account_reference,
        mismatchTest: "ACC-0000",
      },
    ];
  };

  const getOutcomeBadge = (outcome?: VerificationOutcome | null) => {
    if (!outcome) return null;
    switch (outcome) {
      case "MATCH":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-950 text-emerald-400 border border-emerald-800">
            <CheckCircle2 className="w-3.5 h-3.5" /> MATCH
          </span>
        );
      case "MISMATCH":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-950 text-rose-400 border border-rose-800">
            <XCircle className="w-3.5 h-3.5" /> MISMATCH
          </span>
        );
      case "NEEDS_CLARIFICATION":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-950 text-amber-400 border border-amber-800">
            <AlertTriangle className="w-3.5 h-3.5" /> CLARIFICATION NEEDED
          </span>
        );
      case "NOT_PROVIDED":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-800 text-slate-400 border border-slate-700">
            <Clock className="w-3.5 h-3.5" /> NOT PROVIDED
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-800 text-slate-400 border border-slate-700">
            {outcome}
          </span>
        );
    }
  };

  if (loading) {
    return (
      <div className="p-16 text-center space-y-4">
        <Loader2 className="w-8 h-8 text-blue-500 animate-spin mx-auto" />
        <p className="text-slate-400 text-sm">Initializing simulated call session...</p>
      </div>
    );
  }

  if (error && !sessionData) {
    return (
      <div className="p-8 max-w-lg mx-auto bg-rose-950/40 border border-rose-800 rounded-2xl text-center space-y-4">
        <ShieldAlert className="w-8 h-8 text-rose-400 mx-auto" />
        <h2 className="text-lg font-bold text-white">Session Unavailable</h2>
        <p className="text-sm text-rose-300">{error}</p>
        <button
          onClick={() => router.push("/sessions/new")}
          className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg text-xs font-semibold"
        >
          Return to Launcher
        </button>
      </div>
    );
  }

  const customer = sessionData?.customer;

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Session Top Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-xs shadow-lg">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400 font-bold">
            <User className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-slate-400 font-medium">Customer:</span>
              <strong className="text-white text-sm">{customer?.full_name}</strong>
              <span className="font-mono text-slate-500">({customer?.id})</span>
            </div>
            <p className="text-[11px] text-slate-500">
              City: <span className="text-slate-400">{customer?.city}</span> | Postal Code:{" "}
              <span className="text-slate-400 font-mono font-semibold">{customer?.postal_code}</span>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Call Status Badge */}
          {liveState === "idle" ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono bg-slate-800 text-slate-400 border border-slate-700">
              <span className="w-2 h-2 rounded-full bg-slate-500" /> Ready
            </span>
          ) : liveState === "completed" ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono bg-emerald-950 text-emerald-400 border border-emerald-800">
              <Check className="w-3.5 h-3.5" /> Call Finished
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono bg-emerald-950/80 text-emerald-300 border border-emerald-700 animate-pulse">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
              In Call: {formatSeconds(callDurationSeconds)}
            </span>
          )}

          <button
            onClick={() => setIsMuted(!isMuted)}
            className={`p-1.5 rounded-lg border text-xs transition ${
              isMuted
                ? "bg-amber-950 border-amber-800 text-amber-300"
                : "bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-700"
            }`}
            title={isMuted ? "Unmute Agent TTS Voice" : "Mute Agent TTS Voice"}
          >
            {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>

          <button
            onClick={handleCancelSession}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-rose-950 hover:text-rose-400 text-slate-400 border border-slate-700 transition"
          >
            <Ban className="w-3.5 h-3.5" /> Cancel Call
          </button>
        </div>
      </div>

      {/* Progress & Stepper Bar */}
      <div className="space-y-2">
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>
            Question <strong>{currentQIndex + 1}</strong> of <strong>{questions.length}</strong>:{" "}
            <span className="font-mono text-blue-400 uppercase font-semibold">
              {currentQuestion?.field}
            </span>
          </span>
          <span>{Math.round(((currentQIndex + 1) / questions.length) * 100)}% Completed</span>
        </div>
        <div className="h-1.5 w-full bg-slate-900 rounded-full overflow-hidden">
          <div
            className="h-full bg-blue-500 transition-all duration-300"
            style={{ width: `${((currentQIndex + 1) / questions.length) * 100}%` }}
          />
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-950/50 border border-rose-800 rounded-xl text-rose-300 text-sm flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
          {error}
        </div>
      )}

      {/* Grid: Main Call Simulator Stage & Expected KYC Details Cheat Sheet */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Live Call Stage & Live Dialogue */}
        <div className="lg:col-span-2 space-y-6">
          {/* Main Stage */}
          <div className="p-6 sm:p-8 rounded-3xl bg-gradient-to-b from-slate-900/90 to-slate-950 border border-slate-800 space-y-6 relative overflow-hidden shadow-2xl">
            {/* Ambient Live Glow */}
            {liveState === "listening" && (
              <div className="absolute inset-0 bg-blue-500/5 animate-pulse pointer-events-none" />
            )}
            {liveState === "agent_speaking" && (
              <div className="absolute inset-0 bg-emerald-500/5 pointer-events-none" />
            )}

            {/* Stage Header & Mode Switcher */}
            <div className="flex items-center justify-between pb-4 border-b border-slate-800/80">
              <div className="flex items-center gap-2.5">
                <Radio
                  className={`w-4 h-4 ${
                    liveState !== "idle" ? "text-emerald-400 animate-pulse" : "text-slate-500"
                  }`}
                />
                <span className="text-xs font-bold uppercase tracking-wider text-slate-300 font-mono">
                  {liveState === "agent_speaking"
                    ? "Agent Speaking..."
                    : liveState === "listening"
                    ? "Continuous Voice Capture (Speak Now)..."
                    : liveState === "evaluating"
                    ? "Simultaneous KYC Verification..."
                    : liveState === "agent_feedback"
                    ? "Adaptive Verification Feedback..."
                    : "Live Call Simulation Stage"}
                </span>
              </div>

              {/* Mode Toggle */}
              <div className="flex items-center gap-1.5 p-1 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                <button
                  onClick={() => setCallMode("live")}
                  className={`px-2.5 py-1 rounded-md font-semibold transition ${
                    callMode === "live"
                      ? "bg-blue-600 text-white shadow"
                      : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  Continuous Live
                </button>
                <button
                  onClick={() => setCallMode("manual")}
                  className={`px-2.5 py-1 rounded-md font-semibold transition ${
                    callMode === "manual"
                      ? "bg-slate-700 text-white"
                      : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  Manual PTT
                </button>
              </div>
            </div>

            {/* Prompt Box */}
            <div className="p-5 rounded-2xl bg-slate-950/90 border border-slate-800/90 space-y-2 relative">
              <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono">
                <span>QUESTION PROMPT #{currentQIndex + 1}</span>
                <span>ATTEMPTS: {currentAttempts} / 3</span>
              </div>
              <p className="text-lg sm:text-xl font-bold text-white tracking-tight leading-snug">
                &ldquo;{currentQuestion?.prompt_text}&rdquo;
              </p>
            </div>

            {/* Real-time Voice Waves & Activity Center */}
            <div className="p-6 rounded-2xl bg-slate-950/60 border border-slate-800/60 flex flex-col items-center justify-center space-y-4">
              {/* Dynamic Animated Central Orb / Mic */}
              {liveState === "idle" ? (
                <div className="text-center space-y-3">
                  <button
                    onClick={startLiveCall}
                    className="w-20 h-20 rounded-full bg-emerald-600 hover:bg-emerald-500 text-white shadow-xl shadow-emerald-600/30 flex items-center justify-center transition hover:scale-105 mx-auto"
                    title="Connect Live Call"
                  >
                    <PhoneCall className="w-8 h-8" />
                  </button>
                  <p className="text-sm font-semibold text-white">Start Continuous Live Call</p>
                  <p className="text-xs text-slate-400 max-w-sm">
                    Simulates a realistic phone call: questions are spoken aloud, listens to your voice
                    continuously, and evaluates KYC responses immediately in the background.
                  </p>
                </div>
              ) : liveState === "agent_speaking" ? (
                <div className="text-center space-y-3 py-2">
                  <div className="w-20 h-20 rounded-full bg-emerald-950/80 border-2 border-emerald-500 text-emerald-400 flex items-center justify-center mx-auto shadow-lg shadow-emerald-500/20 animate-pulse">
                    <Volume2 className="w-8 h-8 animate-bounce" />
                  </div>
                  <div className="space-y-1">
                    <p className="text-sm font-bold text-emerald-300">Agent Asking Question...</p>
                    <p className="text-xs text-slate-400">Microphone will open automatically when agent finishes.</p>
                  </div>
                </div>
              ) : liveState === "listening" ? (
                <div className="text-center space-y-4 w-full max-w-md py-1">
                  {/* Pulsing Voice Orb & Volume Indicator */}
                  <div
                    className="w-20 h-20 rounded-full bg-blue-600 flex items-center justify-center text-white shadow-xl shadow-blue-600/40 mx-auto transition-transform duration-100"
                    style={{
                      transform: `scale(${1 + Math.min(audioLevel / 60, 0.4)})`,
                    }}
                  >
                    <Mic className="w-8 h-8" />
                  </div>

                  {/* Audio Level Visualizer Bars */}
                  <div className="flex items-center justify-center gap-1 h-8">
                    {[12, 24, 38, 20, 45, 60, 30, 50, 22, 15].map((baseHeight, idx) => {
                      const dynamicHeight = Math.max(6, (audioLevel / 80) * baseHeight);
                      return (
                        <span
                          key={idx}
                          className="w-1.5 rounded-full bg-blue-500 transition-all duration-75"
                          style={{ height: `${dynamicHeight}px` }}
                        />
                      );
                    })}
                  </div>

                  <div className="space-y-2">
                    <div className="flex items-center justify-center gap-2 text-blue-400 font-mono text-sm">
                      <span className="w-2 h-2 rounded-full bg-blue-500 animate-ping" />
                      Listening to your voice... 00:0{recordingSeconds}s
                    </div>
                    <p className="text-xs text-slate-400">
                      Speak your answer naturally. Background silence detection will submit automatically,
                      or click below to submit immediately.
                    </p>
                    <button
                      onClick={finishSpeakingNow}
                      className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white shadow transition"
                    >
                      <Check className="w-3.5 h-3.5" />
                      Done Speaking (Evaluate Now)
                    </button>
                  </div>
                </div>
              ) : liveState === "evaluating" ? (
                <div className="text-center space-y-3 py-4">
                  <Loader2 className="w-12 h-12 text-blue-500 animate-spin mx-auto" />
                  <div className="space-y-1">
                    <p className="text-sm font-bold text-white font-mono">{processingStep}</p>
                    <p className="text-xs text-slate-400">
                      Running local Whisper CPU STT & deterministic KYC matching...
                    </p>
                  </div>
                </div>
              ) : (
                <div className="text-center space-y-3 py-2">
                  <div className="w-20 h-20 rounded-full bg-slate-800 text-slate-300 flex items-center justify-center mx-auto">
                    <Sparkles className="w-8 h-8 text-blue-400" />
                  </div>
                  <p className="text-sm font-semibold text-slate-200">Processing Response Feedback...</p>
                </div>
              )}
            </div>

            {/* In-Call Action Toolbar */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-800">
              <div className="flex items-center gap-2">
                {liveState !== "idle" && (
                  <button
                    onClick={pauseLiveCall}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
                  >
                    <Square className="w-3.5 h-3.5 text-amber-400 fill-current" />
                    Pause Simulation
                  </button>
                )}

                <button
                  onClick={repeatCurrentPrompt}
                  disabled={liveState === "evaluating"}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  Repeat Question
                </button>
              </div>

              <div className="flex items-center gap-2">
                {!isLastQuestion ? (
                  <button
                    onClick={skipToNextQuestion}
                    disabled={liveState === "evaluating"}
                    className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 border border-slate-700 transition"
                  >
                    Skip Question <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                ) : (
                  <button
                    onClick={handleFinalCallCompletion}
                    disabled={liveState === "evaluating"}
                    className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white shadow-lg shadow-emerald-600/30 transition"
                  >
                    Finish Call & Audit <Check className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Real-time Dialogue Log & Instant Verification Stream */}
          <div className="p-6 rounded-3xl bg-slate-900/60 border border-slate-800 space-y-4 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-blue-400" />
                <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
                  Live Conversation & Evaluation Stream
                </h3>
              </div>
              <span className="text-[11px] text-slate-500 font-mono">
                {dialogueLog.length} turns recorded
              </span>
            </div>

            {dialogueLog.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-500">
                Dialogue turns and real-time evaluations will appear here as the call progresses.
              </div>
            ) : (
              <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
                {dialogueLog.map((msg) => (
                  <div
                    key={msg.id}
                    className={`p-3.5 rounded-2xl text-xs space-y-1.5 ${
                      msg.sender === "agent"
                        ? "bg-slate-950/80 border border-slate-800 text-slate-200 ml-4"
                        : msg.sender === "caller"
                        ? "bg-blue-950/40 border border-blue-800/80 text-white mr-4"
                        : "bg-slate-900/40 border border-slate-800/50 text-slate-400 text-center font-mono text-[11px]"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[11px] uppercase tracking-wide flex items-center gap-1.5">
                        {msg.sender === "agent" ? (
                          <>
                            <span className="w-2 h-2 rounded-full bg-emerald-400" />
                            KYC Automated Agent
                          </>
                        ) : msg.sender === "caller" ? (
                          <>
                            <span className="w-2 h-2 rounded-full bg-blue-400" />
                            Caller (You) {msg.attemptNumber ? `[Attempt #${msg.attemptNumber}]` : ""}
                          </>
                        ) : (
                          "System Event"
                        )}
                      </span>
                      <span className="text-[10px] text-slate-500 font-mono">{msg.timestamp}</span>
                    </div>

                    <p className="text-sm font-sans leading-relaxed">{msg.text}</p>

                    {/* Verification outcome pill if caller answer */}
                    {msg.sender === "caller" && msg.outcome && (
                      <div className="pt-2 mt-1 border-t border-blue-900/40 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          {getOutcomeBadge(msg.outcome)}
                          {msg.outcomeReason && (
                            <span className="text-[11px] text-slate-400">
                              {msg.outcomeReason}
                            </span>
                          )}
                        </div>
                        {msg.latencySeconds && (
                          <span className="text-[10px] font-mono text-slate-500">
                            Evaluated in {formatSeconds(msg.latencySeconds)}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                ))}
                <div ref={dialogueEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Customer Ground Truth & Verification Cheat Sheet */}
        <div className="space-y-6">
          <div className="p-6 rounded-3xl bg-slate-900/60 border border-slate-800 space-y-4 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-blue-400" />
                <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
                  Ground Truth Guide & Questions
                </h3>
              </div>
              <button
                onClick={() => setShowCheatSheet(!showCheatSheet)}
                className="text-slate-400 hover:text-slate-200 transition"
              >
                {showCheatSheet ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>
            </div>

            <p className="text-xs text-slate-400">
              Use this reference to easily test spoken questions with matching or intentional mismatching phrases.
            </p>

            {showCheatSheet && (
              <div className="space-y-3">
                {getGroundTruthAnswers().map((item, idx) => {
                  const isCurrent = currentQIndex === idx;
                  return (
                    <div
                      key={item.field}
                      className={`p-3.5 rounded-xl border text-xs space-y-1.5 transition ${
                        isCurrent
                          ? "bg-blue-950/40 border-blue-500/60 ring-1 ring-blue-500/30"
                          : "bg-slate-950/60 border-slate-800/80"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-[10px] font-bold uppercase text-slate-400">
                          Q{idx + 1}: {item.label}
                        </span>
                        {isCurrent && (
                          <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-blue-500 text-white uppercase font-mono">
                            ACTIVE
                          </span>
                        )}
                      </div>

                      <div className="flex items-center justify-between gap-2 font-mono">
                        <span className="text-slate-400 text-[11px]">Expected:</span>
                        <strong className="text-white text-xs">{item.expected}</strong>
                      </div>

                      <div className="pt-1.5 mt-1 border-t border-slate-800/80 space-y-1 text-[11px]">
                        <div className="flex items-start gap-1 text-emerald-400">
                          <span className="font-semibold shrink-0">Pass phrase:</span>
                          <span className="font-mono">{item.spokenPhrase}</span>
                        </div>
                        <div className="flex items-start gap-1 text-rose-400">
                          <span className="font-semibold shrink-0">Fail test:</span>
                          <span className="font-mono">{item.mismatchTest}</span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Quick Postal Code Notice Box */}
          <div className="p-5 rounded-2xl bg-blue-950/20 border border-blue-900/40 space-y-2 text-xs">
            <div className="flex items-center gap-2 text-blue-400 font-bold">
              <Zap className="w-4 h-4" />
              Postal Code / PIN Code Support
            </div>
            <p className="text-slate-300 leading-relaxed text-[11px]">
              Continuous voice matching now supports:
            </p>
            <ul className="list-disc list-inside text-slate-400 text-[11px] space-y-1">
              <li>Digit words: &ldquo;five six zero zero zero one&rdquo;</li>
              <li>Multipliers: &ldquo;five six zero double zero one&rdquo;</li>
              <li>Phonetic: &ldquo;five six oh oh oh one&rdquo;</li>
              <li>Conversational: &ldquo;My postal code is 400001&rdquo;</li>
              <li>Separated numbers: &ldquo;400 001&rdquo; or &ldquo;400-001&rdquo;</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
