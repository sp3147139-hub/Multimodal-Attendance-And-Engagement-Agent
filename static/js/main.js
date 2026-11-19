// Aegis Multimodal Attendance & Engagement Agent
// Client-side interactions and real-time utilities

document.addEventListener('DOMContentLoaded', function () {
  // Initialize tooltips
  const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });
  
  console.log('[*] Aegis Multimodal UI Initialized');
});
