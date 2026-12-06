package br.com.fastcheckin.api;

import br.com.fastcheckin.common.ResourceNotFoundException;
import br.com.fastcheckin.domain.consent.ConsentRequiredException;
import br.com.fastcheckin.domain.facial.FacialException;
import br.com.fastcheckin.domain.ocr.OcrException;
import br.com.fastcheckin.domain.pms.PmsException;
import br.com.fastcheckin.domain.user.SignupException;
import br.com.fastcheckin.security.InvalidCredentialsException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Converte exceções em respostas JSON padronizadas, sem expor detalhes internos
 * nem dados pessoais nas mensagens.
 */
@RestControllerAdvice
public class ApiExceptionHandler {

    public record ApiError(int status, String error, String message, List<String> details) {
    }

    /** Erro de documento lido pela metade: leva os campos lidos ({@code partial}) para o totem pré-preencher. */
    public record ApiErrorWithPartial(
            int status, String error, String message, List<String> details, Map<String, String> partial) {
    }

    @ExceptionHandler(ResourceNotFoundException.class)
    public ResponseEntity<ApiError> handleNotFound(ResourceNotFoundException exception) {
        return build(HttpStatus.NOT_FOUND, exception.getMessage(), List.of());
    }

    @ExceptionHandler(ConsentRequiredException.class)
    public ResponseEntity<ApiError> handleConsentRequired(ConsentRequiredException exception) {
        return build(HttpStatus.UNPROCESSABLE_ENTITY, exception.getMessage(), List.of());
    }

    @ExceptionHandler(OcrException.class)
    public ResponseEntity<Object> handleOcr(OcrException exception) {
        List<String> details = new ArrayList<>();
        details.add("codigo: " + exception.getCode());
        details.addAll(exception.getDetails());
        HttpStatus status = HttpStatus.valueOf(exception.getStatus());
        if (exception.getPartialData().isEmpty()) {
            return ResponseEntity.status(status)
                    .body(new ApiError(status.value(), status.getReasonPhrase(), exception.getMessage(), details));
        }
        // Dados pessoais lidos do documento: só para quem enviou, sem cache.
        return ResponseEntity.status(status)
                .cacheControl(CacheControl.noStore())
                .body(new ApiErrorWithPartial(status.value(), status.getReasonPhrase(), exception.getMessage(),
                        details, exception.getPartialData()));
    }

    @ExceptionHandler(FacialException.class)
    public ResponseEntity<ApiError> handleFacial(FacialException exception) {
        return build(HttpStatus.valueOf(exception.getStatus()), exception.getMessage(),
                List.of("codigo: " + exception.getCode()));
    }

    @ExceptionHandler(PmsException.class)
    public ResponseEntity<ApiError> handlePms(PmsException exception) {
        return build(HttpStatus.valueOf(exception.getStatus()), exception.getMessage(),
                List.of("codigo: " + exception.getCode()));
    }

    @ExceptionHandler(SignupException.class)
    public ResponseEntity<ApiError> handleSignup(SignupException exception) {
        return build(HttpStatus.valueOf(exception.getStatus()), exception.getMessage(), List.of());
    }

    @ExceptionHandler(InvalidCredentialsException.class)
    public ResponseEntity<ApiError> handleInvalidCredentials(InvalidCredentialsException exception) {
        return build(HttpStatus.UNAUTHORIZED, exception.getMessage(), List.of());
    }

    @ExceptionHandler(IllegalArgumentException.class)
    public ResponseEntity<ApiError> handleIllegalArgument(IllegalArgumentException exception) {
        return build(HttpStatus.BAD_REQUEST, exception.getMessage(), List.of());
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiError> handleValidation(MethodArgumentNotValidException exception) {
        List<String> details = exception.getBindingResult().getFieldErrors().stream()
                .map(error -> error.getField() + ": " + error.getDefaultMessage())
                .sorted()
                .toList();
        return build(HttpStatus.BAD_REQUEST, "Dados da requisição inválidos.", details);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<ApiError> handleUnreadableBody(HttpMessageNotReadableException exception) {
        return build(HttpStatus.BAD_REQUEST, "Corpo da requisição ausente ou inválido.", List.of());
    }

    @ExceptionHandler(MethodArgumentTypeMismatchException.class)
    public ResponseEntity<ApiError> handleTypeMismatch(MethodArgumentTypeMismatchException exception) {
        return build(HttpStatus.BAD_REQUEST, "Parâmetro inválido: " + exception.getName() + ".", List.of());
    }

    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ApiError> handleIntegrity(DataIntegrityViolationException exception) {
        return build(
                HttpStatus.CONFLICT,
                "A operação viola uma regra de integridade (registro duplicado ou ainda em uso).",
                List.of()
        );
    }

    private ResponseEntity<ApiError> build(HttpStatus status, String message, List<String> details) {
        return ResponseEntity.status(status)
                .body(new ApiError(status.value(), status.getReasonPhrase(), message, details));
    }
}
