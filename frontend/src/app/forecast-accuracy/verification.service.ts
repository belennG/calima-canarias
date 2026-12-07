import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { API_BASE_URL, REQUEST_TIMEOUT_MS } from '../config';
import { VerificationMetricList } from './verification-metric.model';

@Injectable({ providedIn: 'root' })
export class VerificationService {
  constructor(private readonly http: HttpClient) {}

  getMetrics(): Observable<VerificationMetricList> {
    return this.http.get<VerificationMetricList>(`${API_BASE_URL}/api/v1/verification`, { timeout: REQUEST_TIMEOUT_MS });
  }
}
