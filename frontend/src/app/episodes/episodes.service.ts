import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { API_BASE_URL, REQUEST_TIMEOUT_MS } from '../config';
import { EpisodeList } from './episode.model';

@Injectable({ providedIn: 'root' })
export class EpisodesService {
  constructor(private readonly http: HttpClient) {}

  getEpisodes(): Observable<EpisodeList> {
    return this.http.get<EpisodeList>(`${API_BASE_URL}/api/v1/episodes`, { timeout: REQUEST_TIMEOUT_MS });
  }
}
