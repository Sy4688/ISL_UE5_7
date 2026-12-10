
// ISL Extension Message Forwarder
// Forwards animation commands from Chrome extension to Unreal Engine

window.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'ue_command') {
        console.log('📤 Forwarding to UE:', event.data.command);
        pixelStreaming.emitUIInteraction(event.data.command);
    }
});

console.log('ISL message listener ready');
