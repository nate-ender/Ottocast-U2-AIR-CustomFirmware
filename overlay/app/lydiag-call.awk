# Read the bounded Android logcat dump; output only allowlisted numeric fields.
# No raw logs, phone numbers, caller identities or audio contents are emitted.
function val(s,key,  v) {
    if (!match(s,key "[[:space:]]*-?[0-9]+")) return "null"
    # Match the last signed decimal value without depending on capture-group replacements.
    v=substr(s,RSTART,RLENGTH); if (!match(v,/-?[0-9]+$/)) return "null"
    return substr(v,RSTART,RLENGTH)+0
}
function timefield(s) { return s ~ /^[0-9][0-9]:[0-9][0-9]:[0-9][0-9]\.[0-9][0-9][0-9]$/ ? s : "unknown" }
function push(s) { events[n%24]=s; n++ }
function prefix(t) {return "{\"time\":\"" timefield($2) "\",\"event\":\"" t "\""}
{
    lines++
    if (index($0,"AudioPlayerCreate sampleRate:")) {
        r=val($0,"sampleRate:"); b=val($0,"sampleSize:"); c=val($0,"channels"); t=val($0,"audioType[[:space:]]*:"); i=val($0,"hasInput")
        if (t==8) { telephony++; push(prefix("telephony_stream") ",\"rate_hz\":" r ",\"sample_size\":" b ",\"channels\":" c ",\"audio_type\":" t ",\"has_input\":" i "}") }
    }
    if (index($0,"phone call rate=")) { r=val($0,"phone call rate="); b=val($0,"sz="); telephony++; push(prefix("call_format") ",\"rate_hz\":" r ",\"sample_size\":" b "}") }
    if (index($0,"ReceiveModesChanged") && index($0,"phonecall=")) { p=val($0,"phonecall="); push(prefix("phonecall_mode") ",\"mode_value\":" p "}") }
    l=tolower($0)
    if (l ~ /underrun|overrun|jitter buffer discard excess|warn: bufferms|less bufferms current/) warnings++
    if (l ~ /get .bufferms. value|user set .bufferms.|audio latency offset/) bufferlines++
}
END {
    printf "{\"log_lines\":%d,\"telephony_records\":%d,\"general_buffer_warning_lines\":%d,\"general_buffer_info_lines\":%d,\"events\":[",lines,telephony,warnings,bufferlines
    start=(n>24?n-24:0); for(j=start;j<n;j++){if(j>start)printf ",";printf "%s",events[j%24]}
    print "]}"
}
